"""Auto-contrôle de check.py. Usage : python3 test_check.py (ou pytest)."""
import subprocess
import sys
import tempfile
from pathlib import Path

CHECK = Path(__file__).parent / 'sous-titres-en-fr' / 'check.py'
ALERTE = 'crédit supprimé ou modifié ?'
SANS_ERREUR = 'OK : aucune erreur'
REPLIQUE_EN = "1\n00:00:01,000 --> 00:00:02,000\nIt's fine.\n\n"
REPLIQUE_FR = "1\n00:00:01,000 --> 00:00:02,000\nÇa va.\n\n"


def bloc2(*lignes: str) -> str:
    return "2\n00:00:03,000 --> 00:00:05,000\n" + "\n".join(lignes) + "\n"


CREDIT = bloc2("Synced & corrected by -robtor-", "www.addic7ed.com")


def run_check(original: str, result: str, *options: str) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp, 'a.srt'), Path(tmp, 'a_FR.srt')
        src.write_text(original, encoding='utf-8')
        out.write_text(result, encoding='utf-8')
        done = subprocess.run([sys.executable, str(CHECK), str(src), str(out), *options], capture_output=True, text=True)
        return done.stdout


def test_credit_supprime_est_signale() -> None:
    assert ALERTE in run_check(REPLIQUE_EN + CREDIT, REPLIQUE_FR)


def test_credit_traduit_est_signale() -> None:
    traduit = bloc2("Synchronisé et corrigé par -robtor-", "www.addic7ed.com")
    assert ALERTE in run_check(REPLIQUE_EN + CREDIT, REPLIQUE_FR + traduit)


def test_credit_conserve_ne_declenche_rien() -> None:
    assert SANS_ERREUR in run_check(REPLIQUE_EN + CREDIT, REPLIQUE_FR + CREDIT)


def test_credit_conserve_echappe_aux_autres_controles() -> None:
    credit = bloc2("- Translated by: Bob")  # tiret seul + « nom de locuteur ? » sur une réplique
    assert SANS_ERREUR in run_check(REPLIQUE_EN + credit, REPLIQUE_FR + credit)


def test_replique_avec_correct_by_n_est_pas_un_credit() -> None:
    original = REPLIQUE_EN + bloc2("That's correct, by the way.")
    assert SANS_ERREUR in run_check(original, REPLIQUE_FR + bloc2("C’est exact, au fait."))


PUB = bloc2("Advertise your product or brand here", "contact www.OpenSubtitles.org today")


def test_pub_supprimee_ne_declenche_rien() -> None:
    assert SANS_ERREUR in run_check(REPLIQUE_EN + PUB, REPLIQUE_FR)


def test_pub_conservee_est_signalee() -> None:
    assert 'publicité ?' in run_check(REPLIQUE_EN + PUB, REPLIQUE_FR + PUB)


def test_en_interjection_anglaise_est_signalee() -> None:
    for ligne in ("Uh, I don't know.", "Mm-hm.", "Uh-oh."):
        reste = bloc2(ligne)
        assert 'interjection' in run_check(REPLIQUE_EN + reste, REPLIQUE_EN + reste, '--en'), ligne


def test_en_replique_propre_ne_declenche_rien() -> None:
    # « Agent » en milieu de phrase et « Chef » sont corrects en anglais : pas de règle des grades
    propre = bloc2("I told Agent Gibbs to look.", "Yes, Chef.")
    assert SANS_ERREUR in run_check(REPLIQUE_EN + propre, REPLIQUE_EN + propre, '--en')


def test_en_guillemets_courbes_sont_signales() -> None:
    courbes = bloc2("He said “no”.")
    assert 'typo interdite' in run_check(REPLIQUE_EN + courbes, REPLIQUE_EN + courbes, '--en')


def test_sans_option_en_les_regles_francaises_restent() -> None:
    grade = bloc2("J’ai dit à l’Agent Gibbs de regarder.")
    assert 'majuscule suspecte' in run_check(REPLIQUE_EN + grade, REPLIQUE_FR + grade)


def test_fr_apostrophe_droite_est_signalee() -> None:
    droite = bloc2("C'est exact.")
    assert 'typo interdite' in run_check(REPLIQUE_EN + droite, REPLIQUE_FR + droite)


def test_fr_apostrophe_courbe_ne_declenche_rien() -> None:
    courbe = bloc2("C’est l’agent Gibbs.")
    assert SANS_ERREUR in run_check(REPLIQUE_EN + courbe, REPLIQUE_FR + courbe)


def test_en_apostrophe_droite_gardee_courbe_signalee() -> None:
    droite, courbe = bloc2("I don't know."), bloc2("I don’t know.")
    assert SANS_ERREUR in run_check(REPLIQUE_EN + droite, REPLIQUE_EN + droite, '--en')
    assert 'typo interdite' in run_check(REPLIQUE_EN + courbe, REPLIQUE_EN + courbe, '--en')


def test_fr_majuscule_a_commissaire_est_signalee() -> None:
    grade = bloc2("On a vu le Commissaire Ruiz.")
    assert 'majuscule suspecte' in run_check(REPLIQUE_EN + grade, REPLIQUE_FR + grade)


if __name__ == '__main__':
    tests = [f for name, f in sorted(globals().items()) if name.startswith('test_')]
    failed = []
    for f in tests:
        try:
            f()
        except AssertionError:
            failed.append(f.__name__)
    print('\n'.join(f'ÉCHEC : {name}' for name in failed) or f'OK ({len(tests)} tests)')
    sys.exit(1 if failed else 0)
