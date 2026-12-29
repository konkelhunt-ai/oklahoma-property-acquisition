import unittest
from ok_intake import blocks,notice,select,case_id,append

class Intake(unittest.TestCase):
    def test_lots(self):
        block="Case# CJ-26-001\nStatus: Active\nSale Date: 1/5/2027\nAddress: 123 Main\nAppraisal Amount: $99,000\nMinimum Bid Amount: $66,000.01\n"
        seen=set()
        rows=list(blocks("Creek",block*2+block.replace("123","124")+block.replace("Active","Recalled")+block.replace("1/5","1/6")))
        self.assertEqual(len(select(rows,seen)),4)
        self.assertEqual(select(rows,seen),[])
        self.assertEqual(rows[0][2:4],["CJ-2026-1","2027-01-05"])
        self.assertEqual(rows[0][7],"$66,000.01")
        self.assertEqual(list(blocks("Creek",block.replace("1/5","2/30"))),[])
    def test_notices(self):
        txt="County of origin. Rogers County CJ-2026-33 mortgage foreclosure petition answer"
        self.assertIsNotNone(notice("Rogers",txt,"https://example.org/test"))
        for bad in [txt+" notice of sheriff sale",txt+" CJ-26-34",txt.replace("mortgage","HOA"),txt.replace("Rogers","Payne")]:
            self.assertIsNone(notice("Rogers",bad,""))
        self.assertEqual(case_id("CJ-26-0033"),"CJ-2026-33")
    def test_write(self):
        class Sheet:
            def append_rows(self,rows,**kwargs):
                self.mode=kwargs["value_input_option"]
                return {"updates":{"updatedRows":len(rows),"updatedRange":"Q!A2:B2"}}
            def get(self,*args,**kwargs):
                return [["=literal","HOLD"]]
        sheet=Sheet()
        append(sheet,[["=literal","HOLD"]])
        self.assertEqual(sheet.mode,"RAW")
        with self.assertRaises(RuntimeError):
            append(sheet,[["wrong","HOLD"]])
