from __future__ import annotations
import os, re, sqlite3, secrets
from pathlib import Path
from dotenv import load_dotenv
from authlib.integrations.starlette_client import OAuth, OAuthError
from fastapi import Depends, FastAPI, Header, Cookie, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response, RedirectResponse
from pydantic import BaseModel, Field
from starlette.middleware.sessions import SessionMiddleware
from backend import store
from backend.provider import ProviderNotConfigured, ProviderUnavailable, generate_reply

BASE_DIR=Path(__file__).resolve().parent.parent
WEB_DIR=BASE_DIR/"web"
load_dotenv(BASE_DIR/".env")
store.initialize()
app=FastAPI(title="JARVIS Core API",version="0.5.0",description="Authenticated personal assistant foundation.")
app.add_middleware(SessionMiddleware,secret_key=os.getenv("JARVIS_SESSION_SECRET") or secrets.token_urlsafe(48),same_site="lax",https_only=os.getenv("COOKIE_SECURE","false").lower()=="true",session_cookie="jarvis_oauth_state")
origins=[x.strip() for x in os.getenv("CORS_ORIGINS","http://localhost:8000,http://127.0.0.1:8000").split(",") if x.strip()]
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=True,allow_methods=["GET","POST","PATCH","DELETE"],allow_headers=["Content-Type","Authorization"])
oauth=OAuth()
if os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET"):
 oauth.register(name="google",client_id=os.getenv("GOOGLE_CLIENT_ID"),client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",client_kwargs={"scope":"openid email profile"})

class AuthPayload(BaseModel):
 email:str=Field(min_length=5,max_length=254)
 password:str=Field(min_length=12,max_length=128)
class ChatRequest(BaseModel):
 message:str=Field(min_length=1,max_length=8000)
 language:str=Field(default="en-IN",max_length=12)
class ChatResponse(BaseModel):
 reply:str
 mode:str="setup"
class MemorySetting(BaseModel): enabled:bool
class MemoryNote(BaseModel): note:str=Field(min_length=1,max_length=1000)

def _token(authorization:str|None,cookie:str|None)->str:
 token=cookie or (authorization[7:].strip() if authorization and authorization.startswith("Bearer ") else "")
 if len(token)<32 or len(token)>128: raise HTTPException(status_code=401,detail="Sign in to continue.")
 return token
def require_session(authorization:str|None=Header(default=None),jarvis_session:str|None=Cookie(default=None))->str:
 return _token(authorization,jarvis_session)
def _set_auth_cookie(response:Response,token:str):
 response.set_cookie("jarvis_session",token,httponly=True,secure=os.getenv("COOKIE_SECURE","false").lower()=="true",samesite="lax",path="/",max_age=60*60*24*14)

@app.get("/",include_in_schema=False)
def home():
 f=WEB_DIR/"index.html"
 return FileResponse(f) if f.exists() else HTMLResponse("<h1>JARVIS Core</h1>")
@app.get("/health")
def health():
 return {"status":"ok","service":"jarvis-core","ai_configured":bool(os.getenv("OPENAI_API_KEY","").strip()),"authentication":"email_password_and_google","google_oauth_configured":bool(os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET")),"session_storage":"sqlite"}
@app.post("/api/auth/register")
def register(payload:AuthPayload,response:Response):
 email=payload.email.strip().lower()
 if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email): raise HTTPException(status_code=422,detail="Enter a valid email address.")
 try: user_id=store.create_user(email,payload.password)
 except sqlite3.IntegrityError: raise HTTPException(status_code=409,detail="An account with this email already exists.") from None
 token=store.create_session(user_id); _set_auth_cookie(response,token)
 return {"authenticated":True,"email":email}
@app.post("/api/auth/login")
def login(payload:AuthPayload,response:Response):
 user_id=store.authenticate_user(payload.email,payload.password)
 if not user_id: raise HTTPException(status_code=401,detail="Email or password is incorrect.")
 token=store.create_session(user_id); _set_auth_cookie(response,token)
 return {"authenticated":True,"email":payload.email.strip().lower()}
@app.get("/api/auth/me")
def me(token:str=Depends(require_session)):
 try: return {"authenticated":True,"user":store.user_for_session(token)}
 except KeyError: raise HTTPException(status_code=401,detail="Sign in to continue.") from None
@app.post("/api/auth/logout")
def logout(response:Response,token:str=Depends(require_session)):
 try: store.delete_session(token)
 except KeyError: pass
 response.delete_cookie("jarvis_session",path="/")
 return {"authenticated":False}
@app.get("/api/auth/google")
async def google_login(request:Request):
 if not (os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET")): raise HTTPException(status_code=503,detail="Google sign-in is not configured yet.")
 redirect_uri=os.getenv("GOOGLE_REDIRECT_URI") or str(request.url_for("google_callback"))
 return await oauth.google.authorize_redirect(request,redirect_uri)
@app.get("/api/auth/google/callback",name="google_callback")
async def google_callback(request:Request):
 if not (os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET")): raise HTTPException(status_code=503,detail="Google sign-in is not configured.")
 try:
  token=await oauth.google.authorize_access_token(request)
  info=token.get("userinfo") or await oauth.google.parse_id_token(request,token)
  if not info or not info.get("email") or not info.get("email_verified") or not info.get("sub"): raise HTTPException(status_code=403,detail="Google account email must be verified.")
  user_id=store.google_user(info["email"],info["sub"])
  session_token=store.create_session(user_id)
  response=RedirectResponse("/",status_code=303); _set_auth_cookie(response,session_token); return response
 except OAuthError: raise HTTPException(status_code=401,detail="Google sign-in could not be completed.") from None

@app.get("/api/session")
def read_session(token:str=Depends(require_session)):
 try: return store.get_session(token)
 except KeyError: raise HTTPException(status_code=401,detail="Sign in to continue.") from None
@app.patch("/api/session/memory")
def update_memory(payload:MemorySetting,token:str=Depends(require_session)):
 try: store.set_memory(token,payload.enabled); return {"memory_enabled":payload.enabled}
 except KeyError: raise HTTPException(status_code=401,detail="Sign in to continue.") from None
@app.post("/api/session/memory")
def save_memory(payload:MemoryNote,token:str=Depends(require_session)):
 try: return {"memory_id":store.add_memory(token,payload.note.strip())}
 except PermissionError: raise HTTPException(status_code=403,detail="Enable memory before saving a note.") from None
 except KeyError: raise HTTPException(status_code=401,detail="Sign in to continue.") from None
@app.delete("/api/session/memory/{memory_id}")
def remove_memory(memory_id:int,token:str=Depends(require_session)):
 try: store.delete_memory(token,memory_id); return {"deleted":True}
 except KeyError: raise HTTPException(status_code=401,detail="Sign in to continue.") from None
@app.delete("/api/session/messages")
def clear_messages(token:str=Depends(require_session)):
 try: store.clear_history(token); return {"cleared":True}
 except KeyError: raise HTTPException(status_code=401,detail="Sign in to continue.") from None
@app.delete("/api/session")
def remove_session(response:Response,token:str=Depends(require_session)):
 try: store.delete_session(token)
 except KeyError: pass
 response.delete_cookie("jarvis_session",path="/")
 return {"deleted":True}
@app.post("/api/chat",response_model=ChatResponse)
async def chat(payload:ChatRequest,token:str=Depends(require_session)):
 try:
  history,memories=store.history_for_chat(token)
  reply=await generate_reply(payload.message,payload.language,history,memories)
  store.add_message(token,"user",payload.message); store.add_message(token,"assistant",reply)
  return ChatResponse(reply=reply,mode="live")
 except ProviderNotConfigured:
  return ChatResponse(reply="The JARVIS core is online, but its AI provider key has not been configured on the server yet.",mode="setup")
 except ProviderUnavailable:
  raise HTTPException(status_code=502,detail="The AI service is temporarily unavailable. Please try again shortly.") from None
 except KeyError: raise HTTPException(status_code=401,detail="Sign in to continue.") from None
