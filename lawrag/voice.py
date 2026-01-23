"""The phone line. Twilio turns speech into text and reads the answers out loud."""
from urllib.parse import parse_qsl

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from twilio.request_validator import RequestValidator
from twilio.twiml.voice_response import VoiceResponse

from . import config

GREETING = "Hello, you've reached the automated document assistant. I can't give legal advice."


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


def twiml(reply):
    return Response(str(reply), media_type="text/xml")


@router.post("/voice")
def start():
    reply = VoiceResponse()
    reply.say(GREETING)
    return twiml(reply)
