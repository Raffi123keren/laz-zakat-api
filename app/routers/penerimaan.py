import secrets
from datetime import date, datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Donatur, JenisDana, MetodePembayaran, Penerimaan, StatusTransaksi
from app.schemas import PenerimaanCreate, PenerimaanResponse, PenerimaanUpdate

router = APIRouter(prefix="/api/penerimaan", tags=["Penerimaan Zakat & Infak"])


def generate_ref_number(tgl: date, db: Session) -> str:
    """Generate nomor referensi unik dengan format LAZ-YYYYMMDD-XXXXXX."""
    tanggal_str = tgl.strftime("%Y%m%d")
    for _ in range(10):
        kode_acak = secrets.token_hex(3).upper()
        ref = f"LAZ-{tanggal_str}-{kode_acak}"
        exists = db.query(Penerimaan.id).filter(Penerimaan.ref_number == ref).first()
        if not exists:
            return ref
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Gagal membuat ref_number unik. Silakan coba lagi.",
    )


def find_by_id_or_ref(id_or_ref: str, db: Session) -> Optional[Penerimaan]:
    query = db.query(Penerimaan).options(joinedload(Penerimaan.donatur))
    if id_or_ref.isdigit():
        item = query.filter(Penerimaan.id == int(id_or_ref)).first()
        if item:
            return item
    return query.filter(Penerimaan.ref_number == id_or_ref.strip()).first()


@router.post(
    "",
    response_model=PenerimaanResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Catat transaksi penerimaan Zakat / Infak baru",
)
def create_penerimaan(payload: PenerimaanCreate, db: Session = Depends(get_db)):
    donatur = db.query(Donatur).filter(Donatur.id == payload.id_donatur).first()
    if not donatur:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Donatur dengan id_donatur={payload.id_donatur} tidak ditemukan.",
        )

    ref_number = generate_ref_number(payload.tgl_transaksi, db)

    transaksi = Penerimaan(
        ref_number=ref_number,
        id_donatur=payload.id_donatur,
        jenis_dana=payload.jenis_dana,
        metode_pembayaran=payload.metode_pembayaran,
        no_rekening=payload.no_rekening,
        nama_bank=payload.nama_bank,
        nominal=payload.nominal,
        tgl_transaksi=payload.tgl_transaksi,
        keterangan=payload.keterangan,
        status=StatusTransaksi.MENUNGGU_VERIFIKASI,
    )
    db.add(transaksi)
    db.commit()
    db.refresh(transaksi)

    return (
        db.query(Penerimaan)
        .options(joinedload(Penerimaan.donatur))
        .filter(Penerimaan.id == transaksi.id)
        .first()
    )


@router.get(
    "",
    response_model=List[PenerimaanResponse],
    status_code=status.HTTP_200_OK,
    summary="Daftar transaksi penerimaan dengan filter jenis_dana dan rentang tanggal",
)
def list_penerimaan(
    jenis_dana: Optional[JenisDana] = Query(
        default=None, description="Filter berdasarkan jenis dana"
    ),
    tgl_mulai: Optional[date] = Query(
        default=None, description="Tanggal awal transaksi (YYYY-MM-DD)"
    ),
    tgl_akhir: Optional[date] = Query(
        default=None, description="Tanggal akhir transaksi (YYYY-MM-DD)"
    ),
    status_transaksi: Optional[StatusTransaksi] = Query(
        default=None,
        alias="status",
        description="Filter berdasarkan status transaksi",
    ),
    db: Session = Depends(get_db),
):
    if tgl_mulai and tgl_akhir and tgl_mulai > tgl_akhir:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Parameter tgl_mulai tidak boleh lebih besar dari tgl_akhir.",
        )

    query = db.query(Penerimaan).options(joinedload(Penerimaan.donatur))

    if jenis_dana is not None:
        query = query.filter(Penerimaan.jenis_dana == jenis_dana)
    if tgl_mulai is not None:
        query = query.filter(Penerimaan.tgl_transaksi >= tgl_mulai)
    if tgl_akhir is not None:
        query = query.filter(Penerimaan.tgl_transaksi <= tgl_akhir)
    if status_transaksi is not None:
        query = query.filter(Penerimaan.status == status_transaksi)

    return query.order_by(Penerimaan.tgl_transaksi.desc(), Penerimaan.id.desc()).all()


@router.get(
    "/{id_or_ref}",
    response_model=PenerimaanResponse,
    status_code=status.HTTP_200_OK,
    summary="Tampilkan detail satu transaksi berdasarkan ID atau ref_number",
)
def get_penerimaan_detail(id_or_ref: str, db: Session = Depends(get_db)):
    transaksi = find_by_id_or_ref(id_or_ref, db)
    if not transaksi:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaksi dengan ID atau ref_number '{id_or_ref}' tidak ditemukan.",
        )
    return transaksi


@router.put(
    "/{penerimaan_id}",
    response_model=PenerimaanResponse,
    status_code=status.HTTP_200_OK,
    summary="Ubah/koreksi data transaksi sebelum diverifikasi",
)
def update_penerimaan(
    penerimaan_id: int,
    payload: PenerimaanUpdate,
    db: Session = Depends(get_db),
):
    transaksi = (
        db.query(Penerimaan)
        .options(joinedload(Penerimaan.donatur))
        .filter(Penerimaan.id == penerimaan_id)
        .first()
    )
    if not transaksi:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaksi dengan ID {penerimaan_id} tidak ditemukan.",
        )

    if transaksi.status == StatusTransaksi.TERVERIFIKASI:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transaksi yang sudah diverifikasi tidak dapat diubah.",
        )
    if transaksi.status == StatusTransaksi.DIBATALKAN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transaksi yang sudah dibatalkan tidak dapat diubah.",
        )

    update_data = payload.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tidak ada data yang dikirim untuk diperbarui.",
        )

    new_metode = update_data.get("metode_pembayaran", transaksi.metode_pembayaran)
    new_no_rek = update_data.get("no_rekening", transaksi.no_rekening)
    new_nama_bank = update_data.get("nama_bank", transaksi.nama_bank)

    if new_metode == MetodePembayaran.TRANSFER_BANK:
        if not new_no_rek or not str(new_no_rek).strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="no_rekening wajib diisi jika metode_pembayaran adalah TRANSFER_BANK.",
            )
        if not new_nama_bank or not str(new_nama_bank).strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="nama_bank wajib diisi jika metode_pembayaran adalah TRANSFER_BANK.",
            )
        update_data["no_rekening"] = str(new_no_rek).strip()
        update_data["nama_bank"] = str(new_nama_bank).strip()

    for field, value in update_data.items():
        setattr(transaksi, field, value)

    db.commit()
    db.refresh(transaksi)
    return transaksi


@router.delete(
    "/{penerimaan_id}",
    status_code=status.HTTP_200_OK,
    summary="Batalkan transaksi penerimaan (soft delete)",
)
def delete_penerimaan(penerimaan_id: int, db: Session = Depends(get_db)):
    transaksi = db.query(Penerimaan).filter(Penerimaan.id == penerimaan_id).first()
    if not transaksi:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaksi dengan ID {penerimaan_id} tidak ditemukan.",
        )

    if transaksi.status == StatusTransaksi.DIBATALKAN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Transaksi dengan ID {penerimaan_id} sudah dibatalkan sebelumnya.",
        )

    transaksi.status = StatusTransaksi.DIBATALKAN
    transaksi.deleted_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(transaksi)

    return {
        "message": "Transaksi berhasil dibatalkan (soft delete).",
        "id": transaksi.id,
        "ref_number": transaksi.ref_number,
        "status": transaksi.status.value,
        "deleted_at": transaksi.deleted_at.isoformat(),
    }
