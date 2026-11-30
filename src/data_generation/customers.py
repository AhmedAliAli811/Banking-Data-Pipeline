import random 
from faker import Faker

fake = Faker("ar_EG")
STATUS = ['ACTIVE', 'ACTIVE', 'ACTIVE', 'SUSPENDED', 'CLOSED']
def generate_customer(customer_id):
    return {
        "first_name":fake.first_name(),
        "last_name":fake.last_name(),
        "email":f"{customer_id}.{fake.email()}",
        "phone":fake.unique.phone_number(),
        "date_of_birth": fake.unique.date_of_birth(minimum_age=18),
        "status":random.choice(STATUS)
    }

    
