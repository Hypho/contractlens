# -*- coding: utf-8 -*-
"""
认证 API 路由
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.response import success_response, error_response
from app.services.auth_service import authenticate_user, create_access_token

router = APIRouter(prefix="/auth", tags=["认证"])


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(body: LoginRequest, db: Session = Depends(get_db)):
    """
    用户登录，返回 JWT Token
    POST /api/v1/auth/login
    """
    user = authenticate_user(body.username, body.password, db)
    if not user:
        return error_response(code=401, message="用户名或密码错误")
    if not user.is_active:
        return error_response(code=403, message="账号已被禁用")

    token = create_access_token(user.id, user.username, user.role)
    return success_response(data={"access_token": token, "token_type": "bearer"})


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    """
    获取当前登录用户信息
    GET /api/v1/auth/me
    """
    return success_response(data={
        "id": current_user.id,
        "username": current_user.username,
        "role": current_user.role,
    })
