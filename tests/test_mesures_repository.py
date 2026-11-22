from app.db.repositories.mesures import MesureRepository


def test_manual_timing_is_stored(conn):
    repo = MesureRepository(conn)
    mesure_id = repo.add("F01.pdf", "Lucky", 95)
    stored = [mesure for mesure in repo.list_all() if mesure.id == mesure_id]
    assert stored[0].reference_facture == "F01.pdf"
    assert stored[0].duree_secondes == 95