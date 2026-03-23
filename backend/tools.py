

# tools.py

CUSTOMERS = {"john": "1", "alice": "2", "raj": "3"}

ORDER_DATABASE = {
    "1": {"order_id": "ORD1023", "status": "Out for delivery"},
    "2": {"order_id": "ORD1055", "status": "Processing"},
    "3": {"order_id": "ORD1088", "status": "Delivered"}
}

ACCOUNT_BALANCE = {"1": 2500, "2": 4200, "3": 1800}

LOAN_POLICIES = {
    "personal": {
        "amount": "₹50,000 to ₹15,00,000",
        "period": "12 to 60 months",
        "rate": "10.5% fixed APR",
        "rules": "Requires 750+ credit score and 6 months employment."
    },
    "home": {
        "amount": "Up to ₹5 Crores",
        "period": "Up to 30 years",
        "rate": "8.75% floating",
        "rules": "Max 90% LTV ratio; mandatory property insurance."
    },
    "car": {
        "amount": "Up to 100% on-road price",
        "period": "Up to 7 years",
        "rate": "9.2% fixed",
        "rules": "No foreclosure charges after 2 years."
    }
}

BANK_POLICIES = {
    "rights": "Under RBI 2026 rules, you have the Right to Fair Treatment, Transparency, and Suitability.",
    "grievances": "Report fraud within 5 days to the bank and portal 1930 for 85% loss compensation.",
    "privacy": "We follow the DPDP Act 2023: data is collected only with consent and stored in India.",
    "digital": "2-factor authentication is mandatory. SMS alerts are sent for all transactions over ₹500.",
    "lending": "All loans include a 3-day 'cooling-off' period to cancel without penalty."
}

def get_customer_id(name: str):
    return f"ID for {name} is {CUSTOMERS.get(name.lower(), 'not found')}."

def get_order_status(customer_id: str):
    order = ORDER_DATABASE.get(customer_id)
    return f"Order {order['order_id']} is {order['status']}." if order else "No order found."

def get_account_balance(customer_id: str):
    bal = ACCOUNT_BALANCE.get(customer_id)
    return f"Your balance is ₹{bal}." if bal else "Account not found."

def get_loan_details(loan_type: str):
    lt = loan_type.lower()
    p = LOAN_POLICIES.get(lt)
    if not p: return "We offer Personal, Home, and Car loans. Which would you like?"
    return f"The {lt} loan offers {p['amount']} for {p['period']} at {p['rate']}. Rules: {p['rules']}"

def get_bank_policy(topic: str):
    t = topic.lower()
    for key in BANK_POLICIES:
        if key in t: return BANK_POLICIES[key]
    return "I can explain Rights, Grievances, Privacy, Digital Banking, or Lending rules."


