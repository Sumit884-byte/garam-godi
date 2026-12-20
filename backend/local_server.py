"""Run the whole API on http://localhost:8000 without deploying.

    python backend/local_server.py          in-memory AWS, scripted check-in, demo data loaded
    python backend/local_server.py --aws    real tables, topic and Bedrock, using .env and your AWS login
"""
import argparse
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "agent")]


def create_mock_resources():
    import boto3

    os.environ.update(
        AWS_REGION="us-east-1", HOUSEHOLDS_TABLE="Households", CHECKINS_TABLE="CheckIns", SESSIONS_TABLE="Sessions",
    )
    db = boto3.client("dynamodb", region_name="us-east-1")
    for name, keys in {"Households": ["pk"], "CheckIns": ["pk", "sk"], "Sessions": ["pk"]}.items():
        db.create_table(
            TableName=name,
            BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[{"AttributeName": k, "AttributeType": "S"} for k in keys],
            KeySchema=[{"AttributeName": k, "KeyType": t} for k, t in zip(keys, ["HASH", "RANGE"])],
        )
    sns = boto3.client("sns", region_name="us-east-1")
    os.environ["SNS_TOPIC_ARN"] = sns.create_topic(Name="GaramGodi-ASHA")["TopicArn"]


class Handler(BaseHTTPRequestHandler):
    def serve(self):
        import api
        import checkin_agent

        url = urlsplit(self.path)
        body = self.rfile.read(int(self.headers.get("content-length") or 0)).decode("utf-8")
        event = {
            "rawPath": url.path,
            "queryStringParameters": dict(parse_qsl(url.query)),
            "requestContext": {"http": {"method": self.command}},
            "body": body,
        }
        is_agent = self.command == "POST" and url.path == "/checkin/message"
        res = (checkin_agent if is_agent else api).handler(event, None)
        self.send_response(res["statusCode"])
        for k, v in res["headers"].items():
            self.send_header(k, v)
        self.end_headers()
        if res["statusCode"] != 204:
            self.wfile.write(res["body"].encode("utf-8"))

    do_GET = do_POST = do_OPTIONS = serve


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--aws", action="store_true")
    args.add_argument("--port", type=int, default=8000)
    opts = args.parse_args()

    import seed
    if opts.aws:
        seed.load_env()
    else:
        from moto import mock_aws
        os.environ.update(AWS_ACCESS_KEY_ID="testing", AWS_SECRET_ACCESS_KEY="testing", AGENT_MODE="fallback")
        mock_aws(config={"core": {"mock_credentials": True}}).start()
        create_mock_resources()
        seed.seed_households()
        seed.seed_checkins()
    print(f"API on http://localhost:{opts.port} ({'real AWS' if opts.aws else 'in-memory AWS'})", flush=True)
    ThreadingHTTPServer(("127.0.0.1", opts.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
