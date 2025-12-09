import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Tuple

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
LOG = logging.getLogger("KRS-System")

@dataclass
class KrsRequest:
    nim: str
    nama: str
    total_sks_lulus: int
    sks_diambil: int
    matkul_selesai: List[str]
    matkul_diambil: List[str]
    jadwal_diambil: List[str]

class RuleValidator(ABC):
    @abstractmethod
    def check(self, data: KrsRequest) -> Tuple[bool, str]:
        """Mengembalikan (status, pesan error jika ada)."""
        pass

class MaxSksRule(RuleValidator):
    def __init__(self, batas: int = 22):
        self.batas = batas

    def check(self, data: KrsRequest) -> Tuple[bool, str]:
        if data.total_sks_lulus + data.sks_diambil > self.batas:
            msg = f"Total SKS {data.sks_diambil} melebihi batas {self.batas}"
            LOG.warning(msg)
            return False, msg

        LOG.info("Rule SKS: Valid")
        return True, ""

class PrasyaratMatkulRule(RuleValidator):
    def __init__(self, prasyarat_dict: dict):
        self.map = prasyarat_dict

    def check(self, data: KrsRequest) -> Tuple[bool, str]:
        for mk in data.matkul_diambil:
            prereq = self.map.get(mk, [])
            for req in prereq:
                if req not in data.matkul_selesai:
                    msg = f"Tidak dapat mengambil {mk}: butuh {req}"
                    LOG.error(msg)
                    return False, msg

        LOG.info("Rule Prasyarat: Valid")
        return True, ""

class CekBentrokRule(RuleValidator):

    def __init__(self, jadwal_sekarang: List[str]):
        self.existing_slots = jadwal_sekarang

    def check(self, data: KrsRequest) -> Tuple[bool, str]:
        # Contoh mapping jadwal
        slot_map = {
            "IF101": "Senin-08",
            "IF102": "Selasa-10",
            "IF201": "Kamis-09",
            "MA201": "Rabu-13",
        }

        occupied = set(self.existing_slots + data.jadwal_diambil)

        for mk in data.matkul_diambil:
            slot = slot_map.get(mk)
            if slot and slot in occupied:
                msg = f"Jadwal {mk} bentrok pada slot {slot}"
                LOG.error(msg)
                return False, msg

            if slot:
                occupied.add(slot)

        LOG.info("Rule Jadwal: Valid")
        return True, ""


# =====================================
# COORDINATOR (SRP + DIP)
# =====================================
class KrsValidator:
    """Mengelola kumpulan rule validasi."""

    def __init__(self, rules: List[RuleValidator]):
        self.rules = rules

    def proses(self, data: KrsRequest) -> Tuple[bool, str]:
        LOG.info(f"Mulai proses validasi untuk {data.nama} ({data.nim})")

        for rule in self.rules:
            ok, msg = rule.check(data)
            if not ok:
                return False, msg

        LOG.info("Semua rule valid — KRS diterima.")
        return True, "KRS berhasil diproses."


# =====================================
# DEMO / MAIN
# =====================================
if __name__ == "__main__":

    prasyarat = {
        "IF201": ["IF101"],
        "MA201": ["MA101"]
    }

    request = KrsRequest(
        nim="2411102441041",
        nama="Dana Amalia",
        total_sks_lulus=18,
        sks_diambil=4,
        matkul_selesai=["IF101"],
        matkul_diambil=["IF201"],
        jadwal_diambil=["Selasa-10"]  # contoh jadwal yang sudah terisi
    )

    rules = [
        MaxSksRule(batas=22),
        PrasyaratMatkulRule(prasyarat),
        CekBentrokRule(jadwal_sekarang=["Senin-08"])
    ]

    validator = KrsValidator(rules)
    status, message = validator.proses(request)
    print(status, "|", message)
