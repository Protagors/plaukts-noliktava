import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from app import izveidot_lietotni
from krajums import SqliteKrajums


@pytest.fixture
def krajums(tmp_path):
    return SqliteKrajums(tmp_path / "tests.db")


@pytest.fixture
def klients(krajums):
    return izveidot_lietotni(krajums, TESTING=True, LIETOTAJS="noliktava", PAROLE="testa-parole",
                             SESSION_COOKIE_SECURE=False).test_client()


def sutit(klients, adrese, **lauki):
    """Atver formu, paņem CSRF zīmi un nosūta laukus."""
    zime = re.search(r'name="csrf" value="(\w+)"', klients.get(adrese).text).group(1)
    return klients.post(adrese, data={"csrf": zime, **lauki})


@pytest.fixture
def darbinieks(klients):
    assert sutit(klients, "/pieteikties", lietotajs="noliktava", parole="testa-parole").status_code == 302
    return klients
