import json
import boto3
import os
from rules import triage

dynamodb = boto3.resource('dynamodb')
table_households = dynamodb.Table(os.environ.get('HOUSEHOLDS_TABLE', 'GaramGodi-Households'))
table_checkins = dynamodb.Table(os.environ.get('CHECKINS_TABLE', 'GaramGodi-CheckIns'))

def lambda_handler(event, context):
    """
    Handles Amazon Connect Contact Flow events for IVR check-ins.
    """
    print(f"Received event: {json.dumps(event)}")

    details = event.get("Details", {}).get("ContactData", {})
    attributes = details.get("Attributes", {})

    household_id = attributes.get("householdId", "HH#1")
    step = attributes.get("step", "start")

    # Fetch household details securely
    hh_resp = table_households.get_item(Key={'pk': household_id})
    if 'Item' not in hh_resp:
        return {"statusCode": 404, "body": json.dumps({"error": "Household not found"})}
    household = hh_resp['Item']

    response_cc = {}

    if step == "start":
        response_cc = {
            "Prompt": "Namaste. Garam Godi check-in. Kya bache ke pair thande hain? Haan ke liye 1 dabayein, na ke liye 2 dabayein.",
            "NextStep": "feet_cold",
            "ValidDigits": ["1", "2"]
        }
    elif step == "feet_cold":
        digit = event.get("Details", {}).get("Parameters", {}).get("digits", "2")
        feet_cold = (digit == "1")

        response_cc = {
            "Prompt": "Kya bacha theek se doodh peera hai? Theek se ke liye 1, kam doodh ke liye 2, bilkul nahi ke liye 3 dabayein.",
            "NextStep": "feeding",
            "ValidDigits": ["1", "2", "3"],
            "SavedFeetCold": str(feet_cold)
        }
    elif step == "feeding":
        digit_feeding = event.get("Details", {}).get("Parameters", {}).get("digits", "1")
        feeding_status = "well" if digit_feeding == "1" else "less" if digit_feeding == "2" else "none"

        # Retrieve feet_cold from attributes passed forward from previous step
        feet_cold = (attributes.get("SavedFeetCold", "False") == "True")

        answers = {
            "feet_cold": feet_cold,
            "feeding": feeding_status,
            "kmc_hours": 3.0,
            "hard_to_wake": False,
            "chest_indrawing": False,
        }
        result = triage(answers, float(household.get('birthWeightKg', 2.5)), cold_night=True)

        # Use proper timestamp format or store helper if integrated
        table_checkins.put_item(Item={
            'pk': household_id,
            'sk': '2026-12-20T18:00:00Z',
            'level': result['level'],
            'reasons': result['reasons'],
            'channel': 'ivrcall'
        })

        if result['level'] == 'RED':
            prompt_msg = "Aapke bache ko turant doctor ki zarurat hai. Kripya 108 par call karein. ASHA worker ko is jaanch ke baare mein batayein."
        elif result['level'] == 'AMBER':
            prompt_msg = "Aapke bache ko khyal rakhne ki zarurat hai. Kripya kangaroo mother care badhayein. ASHA worker aapse jaldi milne aayengi."
        else:
            prompt_msg = "Bacha theek hai. Thand se bachane ke liye topi aur raai ke kapde pehnayein. Dhanyawad."

        response_cc = {
            "Prompt": prompt_msg,
            "NextStep": "hangup",
            "TriageLevel": result['level']
        }

    return {
        "amazonConnectInvocationOutput": response_cc
    }
