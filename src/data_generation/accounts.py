import random 

ACCOUNT_TYPES = ['SAVINGS', 'CURRENT']

ACCOUNT_STATUS = ['ACTIVE','ACTIVE','ACTIVE', 'FROZEN', 'CLOSED']

def generate_account(customer_id , account_number):
    return {
        "customer_id":customer_id,
        "account_number":account_number,
        "account_type":random.choice(ACCOUNT_TYPES),
        'currency':"EGP",
        "balance":random.randint(3000 , 1000000),
        "status":random.choice(ACCOUNT_STATUS),
    }
