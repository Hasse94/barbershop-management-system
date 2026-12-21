"""Account endpoints: /auth"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from barbershop.api.dependencies import CurrentUserDep, SessionDep
from barbershop.api.permissions import OwnerDep
from barbershop.api.schemas import BarberAccountCreate, RegisterRequest, TokenResponse, UserRead
from barbershop.auth import AuthService
from barbershop.security import create_access_token
from barbershop.users import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, session: SessionDep) -> User:
    """Create a customer account. Nobody can register as barber or owner here."""
    user = AuthService(session).register_customer(
        data.name, data.phone, data.email, data.password
    )
    session.commit()
    return user


@router.post("/barbers", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_barber_account(data: BarberAccountCreate, session: SessionDep, owner: OwnerDep) -> User:
    """Owner only: give an existing barber a login account."""
    user = AuthService(session).create_barber_account(data.barber_id, data.email, data.password)
    session.commit()
    return user


@router.post("/login", response_model=TokenResponse)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], session: SessionDep
) -> TokenResponse:
    """Log in with email (sent as 'username') and password. Returns a 30-minute token."""
    user = AuthService(session).authenticate(form.username, form.password)
    if user is None:
        # Same answer for a wrong email and a wrong password, on purpose.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResponse(access_token=create_access_token(user.id, user.role.value))


@router.get("/me", response_model=UserRead)
def who_am_i(user: CurrentUserDep) -> User:
    """Show the logged-in account. Needs a valid token."""
    return user
