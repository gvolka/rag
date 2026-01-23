"""The phone line. Twilio turns speech into text and reads the answers out loud."""
from fastapi import APIRouter, Response
from twilio.twiml.voice_response import VoiceResponse

GREETING = "Hello, you've reached the automated document assistant. I can't give legal advice."

router = APIRouter()


def twiml(reply):
    return Response(str(reply), media_type="text/xml")


@router.post("/voice")
def start():
    reply = VoiceResponse()
    reply.say(GREETING)
    return twiml(reply)
