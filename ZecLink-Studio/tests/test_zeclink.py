import unittest
from zeclink import *

class ProtocolTests(unittest.TestCase):
    def test_spec_vector(self):
        uri=f"zcash:{TEST_SAPLING}?amount=1&memo=VGhpcyBpcyBhIHNpbXBsZSBtZW1vLg&message=Thank%20you%20for%20your%20purchase"
        r=inspect(uri,"testnet")
        self.assertEqual(r["total"],"1")
        self.assertEqual(r["payments"][0]["memo"],"This is a simple memo.")
        self.assertEqual(r["payments"][0]["message"],"Thank you for your purchase")
    def test_addresses(self):
        self.assertEqual(address_info(TEST_SAPLING)["receivers"],["Sapling"])
        self.assertEqual(address_info(TEST_TRANSPARENT)["network"],"testnet")
        self.assertEqual(address_info(MAIN_UNIFIED)["receivers"],["P2PKH","Sapling","Orchard"])
        self.assertEqual(address_info(MAIN_UNIFIED.upper())["network"],"mainnet")
    def test_bad_checksum(self):
        for a in (TEST_SAPLING,TEST_TRANSPARENT,MAIN_UNIFIED):
            bad=a[:-1]+("q" if a[-1]!="q" else "p")
            with self.subTest(address=a[:10]),self.assertRaises(RequestError):
                address_info(bad)
    def test_unknown_address(self):
        for a in ("u1fake","zctest","https://example.com","",None):
            with self.subTest(address=a),self.assertRaises(RequestError):
                address_info(a)
    def test_mixed_case(self):
        with self.assertRaises(RequestError):
            address_info(TEST_SAPLING[:2].upper()+TEST_SAPLING[2:])
    def test_round_trip_unicode(self):
        r=build([dict(address=TEST_SAPLING,amount="00.00000001",memo="Сәлем ✨",label="A&B + C",message="a?=b#c")])
        self.assertEqual(r["total"],"0.00000001")
        self.assertEqual(r["payments"][0]["zatoshi"],"1")
        self.assertEqual(r["payments"][0]["memo"],"Сәлем ✨")
        self.assertEqual(r["payments"][0]["label"],"A&B + C")
        self.assertEqual(r,inspect(r["uri"],"testnet",True))
    def test_exact_sum(self):
        r=build([dict(address=TEST_SAPLING,amount="0.1"),dict(address=TEST_SAPLING,amount="0.2")])
        self.assertEqual(r["total"],"0.3")
        self.assertIn("address.1=",r["uri"])
        self.assertEqual(len(r["payments"]),2)
    def test_open_amount(self):
        self.assertIsNone(build([dict(address=TEST_SAPLING)])["total"])
    def test_invalid_amounts(self):
        for amt in ("-1","1e3",".5","1.","1,000","0.123456789","21000000.00000001","NaN"):
            with self.subTest(amount=amt),self.assertRaises(RequestError): zatoshi(amt)
    def test_max_amount(self):
        self.assertEqual(zatoshi("21000000"),MAX_ZAT)
        with self.assertRaises(RequestError):
            build([dict(address=TEST_SAPLING,amount="21000000"),dict(address=TEST_SAPLING,amount="0.00000001")])
    def test_memo_bytes(self):
        self.assertEqual(decode_memo(encode_memo("é"*256))[0],"é".encode()*256)
        with self.assertRaises(RequestError):encode_memo("é"*257)
        for invalid in ("YWJj=","a","++","/w","YR"):
            with self.subTest(invalid=invalid),self.assertRaises(RequestError):decode_memo(invalid)
    def test_transparent_guard_and_memo(self):
        with self.assertRaises(RequestError):build([dict(address=TEST_TRANSPARENT,amount="1")])
        self.assertEqual(build([dict(address=TEST_TRANSPARENT,amount="1")],shielded_only=False)["payments"][0]["type"],"Transparent")
        with self.assertRaises(RequestError):build([dict(address=TEST_TRANSPARENT,memo="test")],shielded_only=False)
        with self.assertRaises(RequestError):build([dict(address=MAIN_UNIFIED,amount="1")],network="mainnet")
    def test_network_mismatch(self):
        with self.assertRaises(RequestError):build([dict(address=TEST_SAPLING)],network="mainnet")
        with self.assertRaises(RequestError):inspect(f"zcash:?address={TEST_SAPLING}&address.1={MAIN_UNIFIED}")
    def test_invalid_uri_vectors(self):
        for uri in (f"zcash:{TEST_SAPLING}?amount=1&amount=2",f"zcash:{TEST_SAPLING}?amount=1%30",
                    f"zcash:?address.0={TEST_SAPLING}",f"zcash:?amount=1&address.1={TEST_SAPLING}",
                    f"zcash://{TEST_SAPLING}",f"zcash:{TEST_SAPLING}?address={TEST_SAPLING}",
                    f"zcash:{TEST_SAPLING}?req-unknown=1",f"zcash:{TEST_SAPLING}?label=%ZZ",
                    f"zcash:{TEST_SAPLING}?memo=YQ=",f"zcash:{TEST_SAPLING}?amount=1#bad",
                    f"zcash:{TEST_SAPLING}?label=hello world"):
            with self.subTest(uri=uri),self.assertRaises(RequestError):inspect(uri)
    def test_optional_parameter(self):
        self.assertTrue(any("Ignored" in w for w in inspect(f"zcash:{TEST_SAPLING}?future=abc")["warnings"]))
    def test_query_form(self):
        self.assertEqual(inspect(f"zcash:?address={TEST_SAPLING}&amount=1")["total"],"1")
    def test_mixed_official(self):
        r=inspect(f"zcash:?address={TEST_TRANSPARENT}&amount=123.456&address.1={TEST_SAPLING}&amount.1=0.789&memo.1=VGhpcyBpcyBhIHVuaWNvZGUgbWVtbyDinKjwn6aE8J-PhvCfjok")
        self.assertEqual(r["total"],"124.245")
        self.assertEqual(len(r["payments"]),2)
    def test_plus_is_literal(self):
        self.assertEqual(inspect(f"zcash:{TEST_SAPLING}?label=a+b")["payments"][0]["label"],"a+b")
    def test_limit(self):
        with self.assertRaises(RequestError):build([dict(address=TEST_SAPLING)]*6)

if __name__=="__main__":unittest.main()
