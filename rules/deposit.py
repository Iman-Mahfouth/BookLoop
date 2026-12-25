"""The deposit payment. Both specs use it."""


def settle_deposit(rental, owner_amount):
    """Share the deposit between the two sides. It works only once for each rental."""
    if rental.deposit_status != "held":
        return False
    if not 0 <= owner_amount <= rental.deposit:
        raise ValueError("The owner's part must be between 0 and the deposit.")

    rental.paid_to_owner = owner_amount
    rental.returned_to_borrower = rental.deposit - owner_amount
    rental.deposit_status = "settled"
    return True
