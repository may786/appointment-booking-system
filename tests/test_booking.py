import unittest
from datetime import datetime,timezone
from booking import BookingStore,BookingError
class TestBookings(unittest.TestCase):
    def setUp(self): self.s=BookingStore(":memory:",now=lambda:datetime(2028,1,1,8,tzinfo=timezone.utc))
    def tearDown(self): self.s.close()
    def book(self,start="2028-01-02T09:00:00Z",resource="R1",service="review"):
        return self.s.book(resource,service,start,"Demo")
    def test_overlap_and_adjacent(self):
        self.book()
        with self.assertRaises(BookingError): self.book("2028-01-02T09:30:00Z")
        self.book("2028-01-02T10:00:00Z")
        self.book(resource="R2")
    def test_availability_and_cancel(self):
        b=self.book()
        self.assertNotIn(b["starts"],self.s.availability("R1","review","2028-01-02"))
        with self.assertRaises(BookingError): self.s.cancel(b["id"],"wrong")
        self.s.cancel(b["id"],b["cancel_token"])
        self.assertIn(b["starts"],self.s.availability("R1","review","2028-01-02"))
    def test_reject_bad_hours_or_past(self):
        for t in ["2028-01-02T08:30:00Z","2028-01-02T16:30:00Z","2027-12-31T09:00:00Z","2028-01-02T09:15:00Z"]:
            with self.assertRaises(BookingError): self.book(t)
    def test_room_separate(self):
        self.book()
        self.assertIn("2028-01-02T09:00:00+00:00",self.s.availability("R2","review","2028-01-02"))
if __name__=="__main__":unittest.main()
