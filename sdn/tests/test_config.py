import unittest
from config.config import HOSTS, HOSTS_POR_SEDE, SEDES


class ConfigTest(unittest.TestCase):
    def test_20_hosts_por_sede_con_el_perfil_de_la_tabla(self):
        self.assertEqual(len(HOSTS), 5 * HOSTS_POR_SEDE)
        self.assertEqual([len(s["hosts"]) for s in SEDES], [HOSTS_POR_SEDE] * 5)
        self.assertEqual(
            [(s["perfil"]["bw"], s["perfil"]["retardo"], s["perfil"]["perdida"])
             for s in SEDES],
            [(100, 20, 0.1), (80, 40, 0.3), (60, 50, 0.5), (80, 45, 0.3), (20, 100, 1.0)],
        )

    def test_mac_e_ip_unicas_y_nombres_que_caben_en_el_ifname(self):
        self.assertEqual(len({h["mac"] for h in HOSTS}), len(HOSTS))
        self.assertEqual(len({h["ip"] for h in HOSTS}), len(HOSTS))
        # Mininet crea <nombre>-eth0: 10 + len("-eth0") = 15, el maximo de Linux.
        self.assertTrue(all(len(h["nombre"]) <= 10 for h in HOSTS))


if __name__ == "__main__":
    unittest.main()
