"""Ühised andmed ja ehitatud sait failidele test_sait*.py. Sait ehitatakse ühe testikäigu jooksul üks kord.

Fail, mis vajab teistsugust ehitust, kirjutab fikstuuri A või sait enda sees üle."""

import pytest

from sait_abi import ehita
import andmekiht


@pytest.fixture(scope="session")
def A():
    return andmekiht.lae()


@pytest.fixture(scope="session")
def sait(A, tmp_path_factory):
    kaust = tmp_path_factory.mktemp("sait")
    failid = ehita.ehita(kaust, A)
    return {f: (kaust / f).read_text(encoding="utf-8") for f in failid}
