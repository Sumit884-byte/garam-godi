"""Build and deploy Garam Godi. Safe to run again after any change.

    python infra/deploy.py                      deploy everything, load demo data, test it
    python infra/deploy.py --check              only report what exists; changes nothing
    python infra/deploy.py --email you@x.com    also subscribe an address to the ASHA messages
    python infra/deploy.py --skip-web --skip-seed

Needs the AWS CLI (signed in), Python, uv (pip install uv) and Node. Deploys to whichever
account the CLI is signed in to. Settings come from .env, created from .env.example if missing.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
ENV_FILE = ROOT / ".env"
STACK = "garam-godi"
sys.path.insert(0, str(ROOT / "backend"))


def step(text):
    print(f"\n== {text}", flush=True)


def stop(text):
    sys.exit(f"\nStopped: {text}")


def run(*cmd, **kwargs):
    exe = shutil.which(cmd[0]) or stop(f"{cmd[0]} is not installed")
    if subprocess.run([exe, *map(str, cmd[1:])], **kwargs).returncode:
        stop(f"command failed: {' '.join(map(str, cmd[:4]))} ...")


def aws(*cmd, missing_ok=False):
    """Run an AWS CLI command and return its JSON. With missing_ok, None if the thing does not exist."""
    res = subprocess.run(
        [shutil.which("aws") or stop("the AWS CLI is not installed"), *map(str, cmd),
         "--region", REGION, "--output", "json", "--no-cli-pager"],
        capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"},
    )
    if res.returncode:
        absent = ("NotFound", "does not exist", "Not Found", "(404)")
        if missing_ok and any(word in res.stderr for word in absent):
            return None
        stop(f"aws {cmd[0]} {cmd[1]}: {res.stderr.strip()}")
    return json.loads(res.stdout) if res.stdout.strip() else {}


def load_env():
    if not ENV_FILE.exists():
        shutil.copy(ROOT / ".env.example", ENV_FILE)
    env = {}
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and not line.startswith("#"):
            env[key.strip()] = value.strip()
    return env


def save_env(**values):
    """Write deployed values back to .env, keeping every other line."""
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
    lines = [next((f"{k}={v}" for k, v in values.items() if line.startswith(f"{k}=")), line) for line in lines]
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def survey(env):
    """Decide which resources to create and which existing ones to reuse."""
    pages = aws("cloudformation", "list-stack-resources", "--stack-name", STACK, missing_ok=True)
    owned = {r["LogicalResourceId"] for r in (pages or {}).get("StackResourceSummaries", [])
             if r["ResourceStatus"] not in ("DELETE_COMPLETE", "DELETE_SKIPPED")}
    params = {
        "HouseholdsTableName": env["HOUSEHOLDS_TABLE"],
        "CheckInsTableName": env["CHECKINS_TABLE"],
        "SessionsTableName": env["SESSIONS_TABLE"],
        "TopicName": env["SNS_TOPIC_ARN"].split(":")[-1],
        "BedrockModelId": env["BEDROCK_MODEL_ID"],
    }

    def decide(flag, logical_id, label, exists):
        create = logical_id in owned or not exists
        params[flag] = "true" if create else "false"
        state = "managed by this stack" if logical_id in owned else "exists, will reuse" if exists else "will create"
        print(f"  {label}: {state}")

    tables = [
        ("CreateHouseholds", "HouseholdsTable", env["HOUSEHOLDS_TABLE"], ["pk"]),
        ("CreateCheckIns", "CheckInsTable", env["CHECKINS_TABLE"], ["pk", "sk"]),
        ("CreateSessions", "SessionsTable", env["SESSIONS_TABLE"], ["pk"]),
    ]
    for flag, logical_id, name, keys in tables:
        found = aws("dynamodb", "describe-table", "--table-name", name, missing_ok=True)
        if found:
            actual = [k["AttributeName"] for k in found["Table"]["KeySchema"]]
            if actual != keys:
                stop(f"table {name} has keys {actual}, but the app needs {keys}. "
                     "Rename it in .env to have a new table created, or delete the old one yourself.")
        decide(flag, logical_id, f"table {name}", bool(found))

    topic = aws("sns", "get-topic-attributes", "--topic-arn", env["SNS_TOPIC_ARN"], missing_ok=True)
    decide("CreateTopic", "AshaTopic", f"topic {params['TopicName']}", bool(topic))

    url = env.get("VITE_API_BASE_URL", "")
    api_id = url.split("//")[-1].split(".")[0]
    if "HttpApi" in owned:
        print("  HTTP API: managed by this stack")
        params.update(ExistingApiId="", CreateStage="true")
    elif api_id and aws("apigatewayv2", "get-api", "--api-id", api_id, missing_ok=True):
        stages = aws("apigatewayv2", "get-stages", "--api-id", api_id)["Items"]
        default = next((s for s in stages if s["StageName"] == "$default"), None)
        if default and not default.get("AutoDeploy"):
            stop(f"API {api_id} has a $default stage without auto-deploy. Turn auto-deploy on, then run this again.")
        params["ExistingApiId"] = api_id
        print(f"  HTTP API {api_id}: exists, will add the routes to it")
        decide("CreateStage", "Stage", "API stage $default", bool(default))
    else:
        print(f"  HTTP API: {api_id + ' was not found in this account, ' if api_id else ''}will create")
        params.update(ExistingApiId="", CreateStage="true")
    return params


def build_bundles():
    for name in ("backend", "agent"):
        shutil.rmtree(BUILD / name, ignore_errors=True)
        (BUILD / name).mkdir(parents=True)
    # uv resolves for Linux even on Windows; pip would pull in Windows-only dependencies.
    run("uv", "pip", "install", "--quiet", "-r", ROOT / "agent/requirements.txt", "--target", BUILD / "agent",
        "--python-version", "3.13", "--python-platform", "x86_64-manylinux_2_28", "--only-binary", ":all:")
    shared = [f for f in (ROOT / "backend").glob("*.py") if f.name not in ("local_server.py", "seed.py")]
    for f in shared:
        shutil.copy(f, BUILD / "backend")
        shutil.copy(f, BUILD / "agent")
    for f in (ROOT / "agent").glob("*.py"):
        shutil.copy(f, BUILD / "agent")
    shutil.copytree(ROOT / "agent/prompts", BUILD / "agent/prompts")
    size = sum(f.stat().st_size for f in (BUILD / "agent").rglob("*") if f.is_file()) / 1e6
    print(f"  agent bundle: {size:.0f} MB unzipped (the Lambda limit is 262 MB)")


def deploy_stack(params, account):
    bucket = f"garam-godi-artifacts-{account}-{REGION}"
    if aws("s3api", "head-bucket", "--bucket", bucket, missing_ok=True) is None:
        extra = [] if REGION == "us-east-1" else ["--create-bucket-configuration", f"LocationConstraint={REGION}"]
        aws("s3api", "create-bucket", "--bucket", bucket, *extra)
        print(f"  created bucket {bucket} for the Lambda code")
    found = aws("cloudformation", "describe-stacks", "--stack-name", STACK, missing_ok=True)
    if found and found["Stacks"][0]["StackStatus"] == "ROLLBACK_COMPLETE":
        # A first deploy that failed leaves an empty stack that cannot be updated.
        print("  removing the empty stack left by a failed first deploy")
        aws("cloudformation", "delete-stack", "--stack-name", STACK)
        aws("cloudformation", "wait", "stack-delete-complete", "--stack-name", STACK)
    packaged = BUILD / "packaged.yaml"
    run("aws", "cloudformation", "package", "--template-file", ROOT / "infra/template.yaml",
        "--s3-bucket", bucket, "--output-template-file", packaged, "--region", REGION, stdout=subprocess.DEVNULL)
    run("aws", "cloudformation", "deploy", "--template-file", packaged, "--stack-name", STACK, "--region", REGION,
        "--capabilities", "CAPABILITY_IAM", "CAPABILITY_AUTO_EXPAND", "--no-fail-on-empty-changeset",
        "--parameter-overrides", *[f"{k}={v}" for k, v in params.items()])
    stack = aws("cloudformation", "describe-stacks", "--stack-name", STACK)["Stacks"][0]
    return {o["OutputKey"]: o["OutputValue"] for o in stack["Outputs"]}


def seed(env):
    creds = aws("configure", "export-credentials", "--format", "process")
    run(sys.executable, ROOT / "backend/seed.py", "--reset", "--checkins", env={
        **os.environ, **env,
        "PYTHONPATH": str(BUILD / "agent"),  # boto3 comes with the agent bundle
        "AWS_ACCESS_KEY_ID": creds["AccessKeyId"], "AWS_SECRET_ACCESS_KEY": creds["SecretAccessKey"],
        **({"AWS_SESSION_TOKEN": creds["SessionToken"]} if creds.get("SessionToken") else {}),
    })


def deploy_web(app_id, api_url):
    web = ROOT / "web"
    if not (web / "node_modules").exists():
        run("npm", "ci", cwd=web)
    run("npm", "run", "build", cwd=web, env={**os.environ, "VITE_API_BASE_URL": api_url})
    archive = shutil.make_archive(str(BUILD / "web"), "zip", web / "dist")
    job = aws("amplify", "create-deployment", "--app-id", app_id, "--branch-name", "main")
    put = urllib.request.Request(job["zipUploadUrl"], data=Path(archive).read_bytes(), method="PUT",
                                 headers={"content-type": "application/zip"})
    urllib.request.urlopen(put, timeout=120).close()
    aws("amplify", "start-deployment", "--app-id", app_id, "--branch-name", "main", "--job-id", job["jobId"])
    for _ in range(60):
        status = aws("amplify", "get-job", "--app-id", app_id, "--branch-name", "main",
                     "--job-id", job["jobId"])["job"]["summary"]["status"]
        if status == "SUCCEED":
            return
        if status in ("FAILED", "CANCELLED"):
            stop(f"Amplify deployment {status}")
        time.sleep(3)
    stop("the Amplify deployment is still running after 3 minutes. Check the Amplify console.")


def smoke_test(api_url):
    def call(path, body=None):
        req = urllib.request.Request(api_url + path, data=json.dumps(body).encode() if body else None,
                                     headers={"content-type": "application/json"})
        for attempt in range(5):  # new routes can take a few seconds to appear
            try:
                with urllib.request.urlopen(req, timeout=35) as res:
                    return json.load(res)
            except urllib.error.HTTPError as e:
                if attempt == 4:
                    stop(f"{path} returned {e.code}: {e.read().decode(errors='replace')}")
                time.sleep(3)

    print(f"  GET /households/1 -> {call('/households/1')['motherName']}")
    print(f"  GET /asha/rekha/tonight -> {len(call('/asha/rekha/tonight'))} homes")
    print(f"  GET /dashboard -> {call('/dashboard')['counts']}")
    # Household 12, one answer only: the check-in stays unfinished, so nothing is saved.
    out = call("/checkin/message", {"householdId": "12", "sessionId": f"smoke-{uuid.uuid4()}", "lang": "hi",
                                    "text": "छूकर देखा, पैर एकदम गुनगुने हैं"})
    print(f"  POST /checkin/message -> engine={out['engine']}: {out['reply']}")
    if out["engine"] != "strands":
        print("\n  WARNING: Bedrock did not answer, so the scripted flow is in use. Check model access for\n"
              "  Claude Haiku 5.5 in the Bedrock console, then the CheckinAgentFunction logs in CloudWatch.")


def main():
    global REGION
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for flag in ("--check", "--skip-web", "--skip-seed"):
        args.add_argument(flag, action="store_true")
    args.add_argument("--email")
    opts = args.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    env = load_env()
    REGION = env["AWS_REGION"]
    step("AWS account")
    me = aws("sts", "get-caller-identity")
    print(f"  signed in as {me['Arn']}")
    if not env.get("SNS_TOPIC_ARN"):
        env["SNS_TOPIC_ARN"] = f"arn:aws:sns:{REGION}:{me['Account']}:GaramGodi-ASHA"
    if me["Account"] != env["SNS_TOPIC_ARN"].split(":")[4]:
        stop(f"you are signed in to account {me['Account']}, but .env is for another account. "
             "Delete .env to start fresh.")

    step("What exists already")
    params = survey(env)
    if opts.check:
        return

    step("Building the Lambda bundles")
    build_bundles()
    step("Deploying the stack (a few minutes the first time)")
    out = deploy_stack(params, me["Account"])
    save_env(SNS_TOPIC_ARN=out["TopicArn"], VITE_API_BASE_URL=out["ApiUrl"])
    if opts.email:
        aws("sns", "subscribe", "--topic-arn", out["TopicArn"], "--protocol", "email", "--notification-endpoint", opts.email)
        print(f"  {opts.email}: open the confirmation email from AWS and click the link")
    if not opts.skip_seed:
        step("Loading synthetic demo data")
        seed(env)
    if not opts.skip_web:
        step("Building and publishing the web app")
        deploy_web(out["WebAppId"], out["ApiUrl"])
    step("Testing the live API")
    smoke_test(out["ApiUrl"])
    step("Done")
    print(f"  API: {out['ApiUrl']}\n  Web: {out['WebUrl']}")


if __name__ == "__main__":
    main()
