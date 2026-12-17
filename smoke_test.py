"""Run with python smoke_test.py from the project root."""

from streamlit.testing.v1 import AppTest

app = AppTest.from_file("app.py", default_timeout=40).run()
assert not app.exception
app.radio[0].set_value("Try example").run()
for name, level in zip(app.selectbox[0].options, ["Low", "Medium", "High"]):
    app.selectbox[0].select(name).run()
    app.button[0].click().run()
    assert not app.exception
    assert any(
        level + " risk" in x.value for x in [*app.error, *app.warning, *app.success]
    )
app.radio[0].set_value("Paste text").run()
app.text_area[0].input(
    "Your internship has a technical interview. No registration fee."
).run()
app.text_area[1].input("Pay a registration fee and send your OTP.").run()
app.button[0].click().run()
assert "High risk" in app.error[0].value
app.button[1].click().run()
assert not app.error and not app.text_area[0].value
print("Three examples, follow-up and reset passed")
app.text_area[0].input("Your internship stipend is 15000 per month").run()
app.button[0].click().run()
assert any("Insufficient information" in item.value for item in app.info)
app.text_area[0].input("Send your OTP").run()
assert not app.error
app.button[0].click().run()
assert "Excerpt only" in app.error[0].value
app.radio[0].set_value("Upload file").run()
assert not app.error
app.file_uploader[0].upload("short.txt",b"Send your OTP").run()
app.checkbox[0].check().run()
app.button[0].click().run()
assert "Excerpt only" in app.error[0].value and "65/100" in app.error[0].value
app.text_area[0].input("Never send your OTP").run()
assert not app.error
app.button[0].click().run()
assert any("Insufficient information" in item.value for item in app.info)
print("Paste, upload, stale result and correction tests passed")
