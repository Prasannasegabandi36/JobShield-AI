from screening import review

cases = [
    ("Please share your OTP", 65),
    ("Send your\nOTP to complete verification.", 65),
    ("Never share your OTP", None),
    ("No interview fee", None),
    ("No registration fee is required", None),
    ("The registration fee is waived.", None),
    ("Registration fee: nil", None),
    ("Please send your resume. Never share your password.", None),
    ("We do not charge any training fees.", None),
    ("Contact HR on WhatsApp", 12),
    ("You have been selected without an interview.", 20),
    ("Pay₹999 now", 40),
    ("Transfer Rs. 499", 40),
    ("No interview required pay ₹999", 60),
    ("No fee. Now pay a security deposit.", 40),
    ("No fee required but send OTP", 65),
    ("Never send OTP. Now send OTP", 65),
    ("Please send 2 copies of your resume", None),
    ("We will pay ₹15,000 per month", None),
    ("Your internship stipend is 15000 per month", None),
    ("We will never ask you to share OTP", None),
    ("No registration fees required. Please pay ₹899 instead.", 40),
    ("Please send your resume and do not share your OTP.", None),
    ("Share your Aadhaar and PAN card", 20),
    ("Pay a registration fee. Send your OTP.", 100),
]
for msg, score in cases:
    label, actual, hits = review(msg, True)
    assert actual == score and label != "Low", (msg, actual, hits)
print(len(cases), "excerpt checks passed")
