import re
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from jwt.exceptions import InvalidTokenError

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import login_limiter, register_limiter
from app.modules.users.models import User
from app.modules.businesses.models import Business
from app.modules.memberships.models import BusinessMembership

from app.modules.auth.schemas import (
    RegisterRequest,
    LoginRequest,
    UserResponse,
    AuthResponse,
)

from app.modules.auth.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
    verify_dummy_password,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)

bearer_scheme = HTTPBearer()


def user_to_response(user: User) -> UserResponse:
    return UserResponse(
        id=str(user.id),
        full_name=user.full_name,
        email=user.email,
        phone=user.phone,
        role=user.role,
        is_active=user.is_active,
    )


def create_business_slug(name: str) -> str:
    """
    Create a URL-friendly slug.
    A random suffix prevents collisions between businesses
    with identical names.
    """
    slug = name.strip().lower()
    slug = re.sub(r"[^\w-]+", "-", slug, flags=re.UNICODE)
    slug = re.sub(r"[-_]+", "-", slug)
    slug = slug.strip("-")

    if not slug:
        slug = "business"

    return f"{slug}-{uuid.uuid4().hex[:10]}"


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    data: RegisterRequest,
    db: Session = Depends(get_db),
    _: None = Depends(register_limiter),
):
    # Check that the user provided at least one contact method.
    conditions = []

    if data.email:
        conditions.append(User.email == str(data.email).lower())

    if data.phone:
        conditions.append(User.phone == data.phone)

    if not conditions:
        raise HTTPException(
            status_code=400,
            detail="Email or phone is required",
        )

    existing_user = db.scalar(
        select(User).where(or_(*conditions))
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email or phone already exists",
        )

    # Business owners must provide a business name.
    if data.role == "business_owner":
        business_name = (data.business_name or "").strip()

        if len(business_name) < 2:
            raise HTTPException(
                status_code=400,
                detail="Business name is required",
            )
    else:
        business_name = None

    # Create the user.
    user = User(
        full_name=data.full_name.strip(),
        email=str(data.email).lower() if data.email else None,
        phone=data.phone,
        password_hash=hash_password(data.password),
        role=data.role,
        is_active=True,
    )

    try:
        db.add(user)
        db.flush()

        # For business owners, create the business and owner membership.
        if data.role == "business_owner":
            business = Business(
                name=business_name,
                slug=create_business_slug(business_name),
                description=data.business_description,
                contact_email=user.email,
                contact_phone=user.phone,
                # BUSINESS_AUTO_APPROVE=false keeps new businesses hidden
                # until an admin sets status = 'active'.
                status="active" if settings.business_auto_approve else "pending",
            )

            db.add(business)
            db.flush()

            membership = BusinessMembership(
                user_id=user.id,
                business_id=business.id,
                role="owner",
            )

            db.add(membership)

        # All records are committed together.
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account or business with conflicting information already exists",
        )

    except Exception:
        db.rollback()
        raise

    token = create_access_token(
        user_id=str(user.id),
        role=user.role,
    )

    return AuthResponse(
        access_token=token,
        user=user_to_response(user),
    )


@router.post(
    "/login",
    response_model=AuthResponse,
)
def login(
    data: LoginRequest,
    db: Session = Depends(get_db),
    _: None = Depends(login_limiter),
):
    identifier = data.identifier.strip()

    user = db.scalar(
        select(User).where(
            or_(
                User.email == identifier.lower(),
                User.phone == identifier,
            )
        )
    )

    if not user:
        # Same work as a real check, so timing does not reveal which
        # accounts exist.
        verify_dummy_password(data.password)

    if not user or not verify_password(
        data.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email, phone or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is disabled",
        )

    token = create_access_token(
        user_id=str(user.id),
        role=user.role,
    )

    return AuthResponse(
        access_token=token,
        user=user_to_response(user),
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_access_token(credentials.credentials)

        user_id = payload.get("sub")

        if not user_id:
            raise credentials_error

        user_uuid = uuid.UUID(str(user_id))

    except (InvalidTokenError, ValueError, TypeError):
        raise credentials_error

    user = db.get(User, user_uuid)

    if not user or not user.is_active:
        raise credentials_error

    return user


@router.get(
    "/me",
    response_model=UserResponse,
)
def get_me(
    current_user: User = Depends(get_current_user),
):
    return user_to_response(current_user)