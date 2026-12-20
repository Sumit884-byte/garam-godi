import boto3
import os

connect_client = boto3.client('connect')

def lambda_handler(event, context):
    """
    Triggered by telephony / API gateway when a missed call is received.
    Initiates an automated outbound call back to the mother using Amazon Connect.
    """
    phone_number = event.get("queryStringParameters", {}).get("phone")
    household_id = event.get("queryStringParameters", {}).get("householdId", "HH#1")

    # AWS Amazon Connect config
    instance_id = os.environ.get("CONNECT_INSTANCE_ID")
    contact_flow_id = os.environ.get("CONNECT_CONTACT_FLOW_ID")
    source_phone = os.environ.get("CONNECT_SOURCE_PHONE")

    if not phone_number:
        return {"statusCode": 400, "body": "Missing phone number"}
    if not phone_number.startswith("+"):
        phone_number = "+91" + phone_number  # Indian numbers

    try:
        response = connect_client.start_outbound_voice_contact(
            DestinationPhoneNumber=phone_number,
            ContactFlowId=contact_flow_id,
            InstanceId=instance_id,
            SourcePhoneNumber=source_phone,
            Attributes={
                "householdId": household_id,
                "step": "start"
            }
        )
        return {
            "statusCode": 200,
            "body": "Callback initiated for household ID: " + household_id
        }
    except Exception as e:
        print(f"Error initiating Connect outbound call: {str(e)}")
        return {"statusCode": 500, "body": str(e)}
