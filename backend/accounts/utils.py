import re


def normalize_phone_number(phone):
    phone = phone.strip()

    if re.fullmatch(r"09[0-9]{9}", phone):
        return "+98" + phone[1:]

    if re.fullmatch(r"\+989[0-9]{9}", phone):
        return phone

    raise ValueError("Invalid Iranian mobile number")