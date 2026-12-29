from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.models import JenisDana, MetodePembayaran, StatusTransaksi


# === DONATUR SCHEMAS ===

class DonaturCreate(BaseModel):
    nama: str = Field(..., min_length=2, max_length=120, examples=["Ahmad Fauzi"])
    nomor_hp: str = Field(..., min_length=8, max_length=25, examples=["081234567890"])
    email: EmailStr = Field(..., examples=["ahmad.fauzi@email.com"])
    alamat: str = Field(..., min_length=5, examples=["Jl. Pemuda No. 12, Gombong"])

    @field_validator("nama", "nomor_hp", "alamat")
    @classmethod
    def strip_non_empty(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field tidak boleh kosong.")
        return cleaned


class PenerimaanRingkasResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ref_number: str
    jenis_dana: JenisDana
    metode_pembayaran: MetodePembayaran
    nominal: Decimal
    tgl_transaksi: date
    status: StatusTransaksi
    keterangan: Optional[str] = None
    created_at: datetime


class DonaturResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nama: str
    nomor_hp: str
    email: EmailStr
    alamat: str
    created_at: datetime


class DonaturDetailResponse(DonaturResponse):
    transaksi: List[PenerimaanRingkasResponse] = []


# === PENERIMAAN SCHEMAS ===

class PenerimaanCreate(BaseModel):
    id_donatur: int = Field(..., gt=0, examples=[1])
    jenis_dana: JenisDana = Field(..., examples=[JenisDana.ZAKAT_MAAL])
    metode_pembayaran: MetodePembayaran = Field(..., examples=[MetodePembayaran.TRANSFER_BANK])
    no_rekening: Optional[str] = Field(default=None, max_length=50, examples=["1234567890"])
    nama_bank: Optional[str] = Field(default=None, max_length=80, examples=["BSI"])
    nominal: Decimal = Field(..., gt=0, decimal_places=2, examples=[500000.00])
    tgl_transaksi: date = Field(..., examples=["2026-12-29"])
    keterangan: Optional[str] = Field(default=None, examples=["Zakat maal tahunan"])

    @model_validator(mode="after")
    def validate_bank_fields(self):
        if self.metode_pembayaran == MetodePembayaran.TRANSFER_BANK:
            if not self.no_rekening or not self.no_rekening.strip():
                raise ValueError("no_rekening wajib diisi jika metode_pembayaran adalah TRANSFER_BANK.")
            if not self.nama_bank or not self.nama_bank.strip():
                raise ValueError("nama_bank wajib diisi jika metode_pembayaran adalah TRANSFER_BANK.")
            self.no_rekening = self.no_rekening.strip()
            self.nama_bank = self.nama_bank.strip()
        else:
            if self.no_rekening:
                self.no_rekening = self.no_rekening.strip() or None
            if self.nama_bank:
                self.nama_bank = self.nama_bank.strip() or None
        return self


class PenerimaanUpdate(BaseModel):
    jenis_dana: Optional[JenisDana] = None
    metode_pembayaran: Optional[MetodePembayaran] = None
    no_rekening: Optional[str] = Field(default=None, max_length=50)
    nama_bank: Optional[str] = Field(default=None, max_length=80)
    nominal: Optional[Decimal] = Field(default=None, gt=0, decimal_places=2)
    tgl_transaksi: Optional[date] = None
    keterangan: Optional[str] = None


class DonaturSingkat(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nama: str
    email: EmailStr


class PenerimaanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ref_number: str
    id_donatur: int
    jenis_dana: JenisDana
    metode_pembayaran: MetodePembayaran
    no_rekening: Optional[str] = None
    nama_bank: Optional[str] = None
    nominal: Decimal
    tgl_transaksi: date
    keterangan: Optional[str] = None
    status: StatusTransaksi
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None
    donatur: Optional[DonaturSingkat] = None


# === LAPORAN SCHEMAS ===

class RingkasanPerJenisDana(BaseModel):
    jenis_dana: JenisDana
    jumlah_transaksi: int
    total_nominal: Decimal


class LaporanRingkasanResponse(BaseModel):
    tgl_mulai: Optional[date] = None
    tgl_akhir: Optional[date] = None
    catatan: str
    rincian_per_jenis_dana: List[RingkasanPerJenisDana]
    total_transaksi: int
    total_keseluruhan: Decimal
