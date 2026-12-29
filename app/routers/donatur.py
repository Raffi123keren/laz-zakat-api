from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Donatur
from app.schemas import DonaturCreate, DonaturDetailResponse, DonaturResponse

router = APIRouter(prefix="/api/donatur", tags=["Donatur / Muzakki"])


@router.post(
    "",
    response_model=DonaturResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Tambah data donatur/muzakki baru",
)
def create_donatur(payload: DonaturCreate, db: Session = Depends(get_db)):
    existing = db.query(Donatur).filter(Donatur.email == payload.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email '{payload.email}' sudah terdaftar.",
        )

    donatur = Donatur(
        nama=payload.nama,
        nomor_hp=payload.nomor_hp,
        email=payload.email,
        alamat=payload.alamat,
    )
    try:
        db.add(donatur)
        db.commit()
        db.refresh(donatur)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Data donatur gagal disimpan karena konflik data unik.",
        )
    return donatur


@router.get(
    "",
    response_model=List[DonaturResponse],
    status_code=status.HTTP_200_OK,
    summary="Tampilkan daftar seluruh donatur/muzakki",
)
def list_donatur(db: Session = Depends(get_db)):
    return db.query(Donatur).order_by(Donatur.id.asc()).all()


@router.get(
    "/{donatur_id}",
    response_model=DonaturDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Tampilkan detail satu donatur beserta riwayat transaksinya",
)
def get_donatur_detail(donatur_id: int, db: Session = Depends(get_db)):
    donatur = (
        db.query(Donatur)
        .options(joinedload(Donatur.transaksi))
        .filter(Donatur.id == donatur_id)
        .first()
    )
    if not donatur:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Donatur dengan ID {donatur_id} tidak ditemukan.",
        )
    return donatur
