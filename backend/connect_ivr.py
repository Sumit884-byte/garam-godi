import json
import boto3
import os
from rules import triage

dynamodb = boto3.resource('dynamodb')
table_households = dynamodb.Table(os.environ.get('HOUSEHOLDS_TABLE', 'Households'))
table_checkins = dynamodb.Table(os.environ.get('CHECKINS_TABLE', 'CheckIns'))

def lambda_handler(event, context):
    """
    Handles Amazon Connect Contact Flow events for IVR check-ins.
    """
    print(f"Received event: {json.dumps(event)}")

    # Extract details from Amazon Connect contact flow invocation
    details = event.get("Details", {}).get("ContactData", {})
    attributes = details.get("Attributes", {})

    household_id = attributes.get("householdId", "HH#1")
    step = attributes.get("step", "start")

    # Fetch household details
    hh_resp = table_households.get_item(Key={'pk': household_id})
    household = hh_resp.get('Item', {'motherName': 'Sunita', 'birthWeightKg': 2.1, 'lang': 'hi'})

    response_cc = {}

    if step == "start":
        # Greeting and Q1: Feet cold? Substitute language words later
        response_cc = {
            "Prompt": "Namaste. Garam Godi check-in. Kya bache ke pair thande hain? Haan ke liye 1 dabayein, na ke liye 2 dabayein.",
            "NextStep": "feet_cold",
            "ValidDigits": ["1", "2"]
        }
    elif step == "feet_cold":
        digit = event.get("Details", {}).get("Parameters", {}).get("digits", "2")
        feet_cold = (digit == "1")

        # Q2: Feeding well? For greater reach, add Rajasthani/Marwari prompts in future
        response_cc = {
            "Prompt": "Kya bacha theek se doodh peera hai? Theek se ke liye 1, kam doodh ke liye 2, bilkul nahi ke liye 3 dabayein.",
            "NextStep": "feeding",
            "ValidDigits": ["1", "2", "3"],
            "SavedFeetCold": feet_cold
        }
    elif step == "feeding":
        digit_feeding = event.get("Details", {}).get("Parameters", {}).get("digits", "1")
        feeding_status = "well" if digit_feeding == "1" else "less" if digit_feeding == "2" else "none"

        hard_to_wake = (event.get("Details", {}).get("Parameters", {}).get("hardToWake", "false") == "true")
        chest_indrawing = (event.get("Details", {}).get("Parameters", {}).get("chestIndrawing", "false") == "true")
        kmc_hours = float(event.get("Details", {}).get("Parameters", {}).get("kmcHours", 3.0))

        # Process all answers and run triage rule
        answers = {
            "feet_cold": feet_cold,
            "feeding": feeding_status,
            "kmc_hours": kmc_hours,
            "hard_to_wake": hard_to_wake,
            "chest_indrawing": chest_indrawing,
        }
        result = triage(answers, float(household.get('birthWeightKg', 2.5)), cold_night=True)

        # Save check-in result to DynamoDB
        table_checkins.put_item(Item={
            'pk': household_id,
            'sk': '2026-12-20T18:00:00Z',  # Substitute dynamic date in production
            'level': result['level'],
            'reasons': result['reasons'],
            'channel': 'ivrcall'
        })

        if result['level'] == 'RED':
            prompt_msg = "Aapke bache ko turant doctor ki zarurat hai. Kripya 108 par call karein. ASHA worker ko suchit kar diya gaya hai."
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