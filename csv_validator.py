import pandas as pd

class CSVValidator:
    @staticmethod
    def validate_bank_statement(path: str):

       df = pd.read_csv(path)

       required_columns = {
        "Date",
        "Description",
        "Debit",
        "Credit",
        "Balance",
      }

       missing_columns = required_columns - set(df.columns)

       if missing_columns:
          raise ValueError(
            f"Missing columns: {', '.join(missing_columns)}"
        )

    


    @staticmethod
    def validate_transaction_history(path: str):

       df = pd.read_csv(path)

       required_columns = {
         "Date",
         "Description",
         "Category",
         "Amount",
     }

       missing_columns = required_columns - set(df.columns)

       if missing_columns:
            raise ValueError(
                f"Missing columns: {', '.join(missing_columns)}"
        )