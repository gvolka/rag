"""The phone line. Twilio turns speech into text and reads the answers out loud."""
from urllib.parse import parse_qsl

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from twilio.request_validator import RequestValidator
from twilio.twiml.voice_response import VoiceResponse

from . import config

GREETING = "Hello, you've reached the automated document assistant. I can't give legal advice."


def twiml(reply):
    return Response(str(reply), media_type="text/xml")


def listen(reply, prompt):
    """Ask something and send what the caller says to /voice/question."""
    reply.gather(input="speech", action="/voice/question", speech_timeout="auto", language="en-US").say(prompt)
    return twiml(reply)


async def from_twilio(request: Request):
    """The form Twilio sent. Its signature is checked first, so nobody else can use the line."""
    phone = config.phone()
    if not phone:
        raise HTTPException(404)
    url, token = phone
    form = dict(parse_qsl((await request.body()).decode(errors="replace"), keep_blank_values=True))
    signature = request.headers.get("X-Twilio-Signature", "")
    if not RequestValidator(token).validate(url + request.url.path, form, signature):
        raise HTTPException(403)
    return form


router = APIRouter(dependencies=[Depends(from_twilio)])


@router.post("/voice")
def start():
    reply = VoiceResponse()
    reply.say(GREETING)
    return listen(reply, "What would you like to know?")


@router.post("/voice/question")
def question(form: dict = Depends(from_twilio)):
    reply = VoiceResponse()
    reply.say(f"You asked: {form.get('SpeechResult', '')}")
    return twiml(reply)
