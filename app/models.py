import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


class JenisDana(str, enum.Enum):
    ZAKAT_FITRAH = "ZAKAT_FITRAH"
    ZAKAT_MAAL = "ZAKAT_MAAL"
    INFAK_TERIKAT = "INFAK_TERIKAT"
    INFAK_TIDAK_TERIKAT = "INFAK_TIDAK_TERIKAT"


class MetodePembayaran(str, enum.Enum):
    TUNAI = "TUNAI"
    TRANSFER_BANK = "TRANSFER_BANK"
    QRIS = "QRIS"


class StatusTransaksi(str, enum.Enum):
    MENUNGGU_VERIFIKASI = "MENUNGGU_VERIFIKASI"
    TERVERIFIKASI = "TERVERIFIKASI"
    DIBATALKAN = "DIBATALKAN"


def utc_now():
    return datetime.now(timezone.utc)


class Donatur(Base):
    __tablename__ = "donatur"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    nama = Column(String(120), nullable=False)
    nomor_hp = Column(String(25), nullable=False)
    email = Column(String(120), unique=True, nullable=False, index=True)
    alamat = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    transaksi = relationship(
        "Penerimaan",
        back_populates="donatur",
        cascade="all, delete-orphan",
        order_by="desc(Penerimaan.created_at)",
    )


class Penerimaan(Base):
    __tablename__ = "penerimaan"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    ref_number = Column(String(32), unique=True, nullable=False, index=True)
    id_donatur = Column(
        Integer,
        ForeignKey("donatur.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    jenis_dana = Column(Enum(JenisDana), nullable=False, index=True)
    metode_pembayaran = Column(Enum(MetodePembayaran), nullable=False)
    no_rekening = Column(String(50), nullable=True)
    nama_bank = Column(String(80), nullable=True)
    nominal = Column(Numeric(15, 2), nullable=False)
    tgl_transaksi = Column(Date, nullable=False, index=True)
    keterangan = Column(Text, nullable=True)
    status = Column(
        Enum(StatusTransaksi),
        default=StatusTransaksi.MENUNGGU_VERIFIKASI,
        nullable=False,
        index=True,
    )
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    donatur = relationship("Donatur", back_populates="transaksi")
