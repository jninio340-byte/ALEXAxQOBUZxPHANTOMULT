"""Sortie Sendspin du PC dans Music Assistant 2.11, sur des lecteurs fictifs."""
import unittest

from controle_pc import verifier_destination
from lambda_function import Refus


LECTEUR = "lecteur-fictif"
CLIENT = "client-fictif"
APPAREIL = dict(model="sendspin-cli", manufacturer="sendspin-cpp-cli", identifiers={"uuid": CLIENT})
SORTIE = dict(output_protocol_id=CLIENT, protocol_domain="sendspin", available=True)
ETAT = dict(player_id=LECTEUR, provider="sendspin", type="player", available=True, enabled=True,
            device_info=APPAREIL, active_source=LECTEUR, active_output_protocol=CLIENT,
            output_protocols=[SORTIE], volume_control=CLIENT)


class TestSortieSendspin(unittest.TestCase):
    def test_sortie_unique_du_client_associe(self):
        for controle in (CLIENT, "native"):
            with self.subTest(controle=controle):
                verifier_destination(dict(ETAT, volume_control=controle), LECTEUR, CLIENT)

    def test_anciens_lecteurs_sans_liste_de_protocoles(self):
        for client, appareil in ((CLIENT, APPAREIL), (None, {"model": "Web Player"})):
            for protocole in (None, "native"):
                with self.subTest(client=client, protocole=protocole):
                    etat = dict(ETAT, device_info=appareil, active_output_protocol=protocole)
                    del etat["output_protocols"], etat["volume_control"]
                    verifier_destination(etat, LECTEUR, client)

    def test_protocole_absent_invalide_ou_multiple(self):
        incomplet = ETAT.copy()
        del incomplet["output_protocols"]
        with self.assertRaises(Refus):
            verifier_destination(incomplet, LECTEUR, CLIENT)
        autre = dict(SORTIE, output_protocol_id="autre", available=False)
        for sorties in (None, [], SORTIE, [None], [CLIENT], [SORTIE, SORTIE], [SORTIE, autre]):
            with self.subTest(sorties=sorties), self.assertRaises(Refus):
                verifier_destination(dict(ETAT, output_protocols=sorties), LECTEUR, CLIENT)

    def test_tous_les_attributs_de_la_sortie_sont_requis(self):
        for champ, valeur in (("output_protocol_id", "autre"), ("protocol_domain", "airplay"),
                              ("available", False), ("available", 1)):
            for absent in (True, False):
                with self.subTest(champ=champ, valeur=valeur, absent=absent):
                    sortie = dict(SORTIE, **{champ: valeur})
                    if absent:
                        del sortie[champ]
                    with self.assertRaises(Refus):
                        verifier_destination(dict(ETAT, output_protocols=[sortie]), LECTEUR, CLIENT)

    def test_controle_du_volume_obligatoire_et_local(self):
        for controle in (None, "", "none", "autre", LECTEUR):
            with self.subTest(controle=controle), self.assertRaises(Refus):
                verifier_destination(dict(ETAT, volume_control=controle), LECTEUR, CLIENT)
        incomplet = ETAT.copy()
        del incomplet["volume_control"]
        with self.assertRaises(Refus):
            verifier_destination(incomplet, LECTEUR, CLIENT)

    def test_protocole_actif_et_sortie_doivent_identifier_le_client_associe(self):
        for client in (None, "", "autre"):
            with self.subTest(client=client), self.assertRaises(Refus):
                verifier_destination(ETAT, LECTEUR, client)
        for changement in (dict(active_output_protocol="autre"),
                           dict(active_output_protocol="autre", volume_control="autre",
                                output_protocols=[dict(SORTIE, output_protocol_id="autre")])):
            with self.subTest(changement=changement), self.assertRaises(Refus):
                verifier_destination(dict(ETAT, **changement), LECTEUR, CLIENT)
        vide = dict(ETAT, active_output_protocol="", volume_control="native",
                    output_protocols=[dict(SORTIE, output_protocol_id="")],
                    device_info=dict(APPAREIL, identifiers={"uuid": ""}))
        with self.assertRaises(Refus):
            verifier_destination(vide, LECTEUR, "")

    def test_sortie_par_identifiant_interdite_au_lecteur_web(self):
        for modele in ("Web Player", "Web Browser"):
            for client in (None, CLIENT):
                with self.subTest(modele=modele, client=client), self.assertRaises(Refus):
                    web = dict(ETAT, device_info=dict(APPAREIL, model=modele))
                    verifier_destination(web, LECTEUR, client)

    def test_identite_disponibilite_et_routage_restent_verifies(self):
        for changement in (dict(device_info=dict(APPAREIL, identifiers={"uuid": "autre"})),
                           dict(device_info=dict(APPAREIL, identifiers={})),
                           dict(device_info=dict(APPAREIL, manufacturer="autre")),
                           dict(player_id="autre"), dict(provider="airplay"), dict(type="group"),
                           dict(available=False), dict(enabled=False), dict(needs_setup=True),
                           dict(active_source="radio"), dict(synced_to="autre"), dict(active_group="groupe"),
                           dict(group_members=[LECTEUR, "autre"]), dict(static_group_members=["autre"])):
            with self.subTest(changement=changement), self.assertRaises(Refus):
                verifier_destination(dict(ETAT, **changement), LECTEUR, CLIENT)


if __name__ == "__main__":
    unittest.main()
