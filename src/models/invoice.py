class Invoice:
    def __init__(self, invoice_id, vendor, amount, date, invoice_type, image_path):
        self.invoice_id = invoice_id
        self.vendor = vendor
        self.amount = amount
        self.date = date
        self.invoice_type = invoice_type
        self.image_path = image_path

    def to_dict(self):
        return {
            "invoice_id": self.invoice_id,
            "vendor": self.vendor,
            "amount": self.amount,
            "date": self.date,
            "invoice_type": self.invoice_type,
            "image_path": self.image_path
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            invoice_id=data["invoice_id"],
            vendor=data["vendor"],
            amount=data["amount"],
            date=data["date"],
            invoice_type=data["invoice_type"],
            image_path=data["image_path"]
        )