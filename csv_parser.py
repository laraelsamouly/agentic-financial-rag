import pandas as pd

class CSVParser:
    @staticmethod
    def parse_bank_statement(path: str):

       df = pd.read_csv(path)

       return df.to_dict(orient="records")


    @staticmethod
    def parse_transaction_history(path: str):

       df = pd.read_csv(path)

       return df.to_dict(orient="records")