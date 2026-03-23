
import os
import uuid
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from livekit import api
from dotenv import load_dotenv

load_dotenv()

# THIS LINE IS CRITICAL - Uvicorn looks for this 'app' variable
app = FastAPI() 

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY")
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET")

@app.get("/get-token")
def get_token():
    try:
        unique_identity = f"user_{uuid.uuid4().hex[:6]}"
        dynamic_room = f"room_{uuid.uuid4().hex[:4]}"

        # Fixed Bug: The user token should NOT have agent=True privileges.
        grant = api.VideoGrants(
            room_join=True,
            room=dynamic_room, 
            can_publish=True,
            can_subscribe=True
        )

        token = (
            api.AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
            .with_identity(unique_identity)
            .with_grants(grant)
            .to_jwt()
        )

        print(f"✅ Generated token for user {unique_identity} in room {dynamic_room}")
        return {"token": token, "room": dynamic_room}
    except Exception as e:
        print(f"❌ Token Generation Error: {e}")
        from fastapi import HTTPException
        raise HTTPException(status_code=500, detail=str(e))