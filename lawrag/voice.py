"""The phone line. Twilio turns speech into text and reads the answers out loud."""
from urllib.parse import parse_qsl

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from twilio.request_validator import RequestValidator
from twilio.twiml.voice_response import VoiceResponse

from . import answer, config, search

GREETING = "Hello, you've reached the automated document assistant. I can't give legal advice."


def twiml(reply):
    return Response(str(reply), media_type="text/xml")


def listen(reply, prompt):
    """Ask something and send what the caller says to /voice/question."""
    reply.gather(input="speech", action="/voice/question", speech_timeout="auto", language="en-US").say(prompt)
    return twiml(reply)


def find_answer(client, asked):
    with search.one_at_a_time:
        hits = search.search(client, asked)
    *_, (_, result) = answer.stream(asked, hits, spoken=True)
    return result


def source(cited):
    return f"That is from {cited['title'].replace(' / ', ' and ')}, page {cited['page']}."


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
def question(request: Request, form: dict = Depends(from_twilio)):
    reply = VoiceResponse()
    result = find_answer(request.app.state.index, form.get("SpeechResult", ""))
    reply.say(result.text)
    if result.citations:
        reply.say(source(result.citations[0]))
    return listen(reply, "Is there anything else?")
