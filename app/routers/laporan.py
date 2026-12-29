from datetime import date
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import JenisDana, Penerimaan, StatusTransaksi
from app.schemas import LaporanRingkasanResponse, RingkasanPerJenisDana

router = APIRouter(prefix="/api/laporan", tags=["Ringkasan & Laporan"])


@router.get(
    "/ringkasan",
    response_model=LaporanRingkasanResponse,
    status_code=status.HTTP_200_OK,
    summary="Ringkasan total penerimaan per jenis_dana dan total keseluruhan",
)
def get_ringkasan_laporan(
    tgl_mulai: Optional[date] = Query(
        default=None, description="Filter tanggal awal transaksi (YYYY-MM-DD)"
    ),
    tgl_akhir: Optional[date] = Query(
        default=None, description="Filter tanggal akhir transaksi (YYYY-MM-DD)"
    ),
    db: Session = Depends(get_db),
):
    if tgl_mulai and tgl_akhir and tgl_mulai > tgl_akhir:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Parameter tgl_mulai tidak boleh lebih besar dari tgl_akhir.",
        )

    query = db.query(
        Penerimaan.jenis_dana,
        func.count(Penerimaan.id).label("jumlah_transaksi"),
        func.coalesce(func.sum(Penerimaan.nominal), 0).label("total_nominal"),
    ).filter(Penerimaan.status != StatusTransaksi.DIBATALKAN)

    if tgl_mulai is not None:
        query = query.filter(Penerimaan.tgl_transaksi >= tgl_mulai)
    if tgl_akhir is not None:
        query = query.filter(Penerimaan.tgl_transaksi <= tgl_akhir)

    rows = query.group_by(Penerimaan.jenis_dana).all()
    grouped = {
        row.jenis_dana: (int(row.jumlah_transaksi), Decimal(str(row.total_nominal)))
        for row in rows
    }

    rincian = []
    total_transaksi = 0
    total_keseluruhan = Decimal("0.00")

    for jenis in JenisDana:
        jumlah, total = grouped.get(jenis, (0, Decimal("0.00")))
        rincian.append(
            RingkasanPerJenisDana(
                jenis_dana=jenis,
                jumlah_transaksi=jumlah,
                total_nominal=total.quantize(Decimal("0.01")),
            )
        )
        total_transaksi += jumlah
        total_keseluruhan += total

    return LaporanRingkasanResponse(
        tgl_mulai=tgl_mulai,
        tgl_akhir=tgl_akhir,
        catatan="Transaksi berstatus DIBATALKAN tidak dihitung dalam ringkasan.",
        rincian_per_jenis_dana=rincian,
        total_transaksi=total_transaksi,
        total_keseluruhan=total_keseluruhan.quantize(Decimal("0.01")),
    )
