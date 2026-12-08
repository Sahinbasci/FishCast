"""Oturumdaki kullanıcının profili ve favori meraları."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status
from sqlmodel import col, select

from app.core.errors import RESPONSES_401, RESPONSES_404, ErrorResponse
from app.core.security import hash_password, verify_password
from app.db import utcnow
from app.dependencies import CatalogDep, CurrentUserDep, SessionDep, ValidSpotDep
from app.models.tables import CatchReport, FavoriteSpot, User
from app.schemas.auth import FavoriteOut, UserPublic, UserUpdate

router = APIRouter(prefix="/users/me", tags=["Users"], responses=RESPONSES_401)


@router.get("", response_model=UserPublic, summary="Profilim")
def read_me(user: CurrentUserDep) -> User:
    """Token sahibinin profil bilgileri."""
    return user


@router.patch(
    "",
    response_model=UserPublic,
    summary="Profilimi güncelle",
    responses={400: {"model": ErrorResponse, "description": "Mevcut parola hatalı ya da eksik"}},
)
def update_me(data: UserUpdate, user: CurrentUserDep, session: SessionDep) -> User:
    """Görünen adı ve/veya parolayı değiştirir. Parola değişikliği mevcut parolayı ister."""
    if data.new_password is not None:
        if not data.current_password or not verify_password(data.current_password, user.hashed_password):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Mevcut parola hatalı.")
        user.hashed_password = hash_password(data.new_password)
    if data.display_name is not None:
        user.display_name = " ".join(data.display_name.split())
    session.add(user)
    session.commit()
    session.refresh(user)
    return user



@router.delete("", status_code=status.HTTP_204_NO_CONTENT, summary="Hesabımı sil")
def delete_me(user: CurrentUserDep, session: SessionDep) -> None:
    """Hesabı, favorileri ve kullanıcının tüm av raporlarını kalıcı olarak siler."""
    reports = session.exec(
        select(CatchReport).where(
            col(CatchReport.identity_type) == "user", col(CatchReport.owner_id) == str(user.id)
        )
    ).all()
    for report in reports:
        session.delete(report)
    session.delete(user)
    session.commit()

def _favorite_out(favorite: FavoriteSpot, catalog: CatalogDep) -> FavoriteOut:
    spot = catalog.get_spot(favorite.spot_id)
    return FavoriteOut(
        spot_id=favorite.spot_id,
        spot_name=spot.name if spot else favorite.spot_id,
        region_id=spot.region_id.value if spot else "unknown",
        created_at=favorite.created_at,
    )


@router.get("/favorites", response_model=list[FavoriteOut], summary="Favori meralarım")
def list_favorites(user: CurrentUserDep, session: SessionDep, catalog: CatalogDep) -> list[FavoriteOut]:
    """Favoriler, eklenme sırasına göre (yeniden eskiye)."""
    favorites = session.exec(
        select(FavoriteSpot)
        .where(col(FavoriteSpot.user_id) == user.id)
        .order_by(col(FavoriteSpot.created_at).desc())
    ).all()
    return [_favorite_out(f, catalog) for f in favorites]


@router.put(
    "/favorites/{spot_id}",
    response_model=FavoriteOut,
    summary="Merayı favorilere ekle",
    responses={201: {"description": "Eklendi"}, 200: {"description": "Zaten favorideydi"}, **RESPONSES_404},
)
def add_favorite(
    spot: ValidSpotDep, user: CurrentUserDep, session: SessionDep, catalog: CatalogDep, response: Response
) -> FavoriteOut:
    """İdempotent: aynı merayı iki kez eklemek hata vermez (201 → ilk ekleme, 200 → zaten vardı)."""
    assert user.id is not None  # kayıtlı kullanıcının her zaman kimliği vardır
    favorite = session.get(FavoriteSpot, (user.id, spot.id))
    if favorite is None:
        favorite = FavoriteSpot(user_id=user.id, spot_id=spot.id, created_at=utcnow())
        session.add(favorite)
        session.commit()
        session.refresh(favorite)
        response.status_code = status.HTTP_201_CREATED
    return _favorite_out(favorite, catalog)


@router.delete(
    "/favorites/{spot_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Merayı favorilerden çıkar",
    responses=RESPONSES_404,
)
def remove_favorite(spot: ValidSpotDep, user: CurrentUserDep, session: SessionDep) -> None:
    """Favoriden çıkarır; favoride değilse 404."""
    favorite = session.get(FavoriteSpot, (user.id, spot.id))
    if favorite is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bu mera favorilerinizde değil.")
    session.delete(favorite)
    session.commit()
