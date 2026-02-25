from ibm_watson import NaturalLanguageUnderstandingV1
from ibm_cloud_sdk_core.authenticators import IAMAuthenticator
from ibm_watson.natural_language_understanding_v1 import Features, SentimentOptions, EmotionOptions
import os
from dotenv import load_dotenv

# Load .env variables
load_dotenv()

# Load API details from environment variables
API_KEY = os.getenv("WATSON_API_KEY")
API_URL = os.getenv("WATSON_URL")
API_VERSION = os.getenv("WATSON_VERSION")

# Authenticate Watson NLU
authenticator = IAMAuthenticator(API_KEY)
nlu = NaturalLanguageUnderstandingV1(
    version=API_VERSION,
    authenticator=authenticator
)

# Set service URL
nlu.set_service_url(API_URL)

# Send a test request to Watson NLU
response = nlu.analyze(
    text="This is a test message for Watson NLU.",
    features=Features(
        sentiment=SentimentOptions(),
        emotion=EmotionOptions()
    )
).get_result()

# Print the JSON response
print("Watson NLU Test Result:")
print(response)
