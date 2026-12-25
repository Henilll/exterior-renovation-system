import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
import jwt
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session
from .config import SECRET, ENV
from .db import db
from .models import User

def hash_password(password):
    salt=secrets.token_bytes(16)
    digest=hashlib.scrypt(password.encode(),salt=salt,n=16384,r=8,p=1)
    return salt.hex()+":"+digest.hex()

def check_password(password, stored):
    if not stored: return False
    try:
        salt,digest=stored.split(":")
        actual=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1)
        return hmac.compare_digest(actual.hex(),digest)
    except ValueError: return False

def issue(user, response):
    token=jwt.encode({"sub":user.id,"exp":datetime.now(timezone.utc)+timedelta(days=7)},SECRET,algorithm="HS256")
    response.set_cookie("studio_session",token,httponly=True,secure=ENV=="production",samesite="strict",max_age=604800,path="/")
    return {"id":user.id,"name":user.name,"email":user.email,"role":user.role}

def current(request:Request, session:Session=Depends(db)):
    auth=request.headers.get("Authorization","")
    token=auth[7:] if auth.startswith("Bearer ") else request.cookies.get("studio_session","")
    try:
        payload=jwt.decode(token,SECRET,algorithms=["HS256"],options={"require":["sub","exp"]})
        user=session.get(User,payload["sub"])
        if not user: raise ValueError()
        return user
    except (jwt.PyJWTError,ValueError):
        raise HTTPException(401,"Please sign in")
