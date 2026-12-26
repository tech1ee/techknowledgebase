"""Streamlit 1.66.1 AppTest: no browser, model, or network call."""
from pathlib import Path
from streamlit.testing.v1 import AppTest

app = AppTest.from_file(str(Path(__file__).with_name('conversational_rag_ui.py'))).run()
assert not app.exception
app.chat_input[0].set_value('What is the return window?').run()
assert not app.exception
assert app.session_state['revision'] == 1
app.chat_input[0].set_value('What about opened items?').run()
assert not app.exception
assert app.session_state['results'][-1]['standalone'] == 'opened return window'
assert any(t.value == 'Opened return window: 7 days.' for t in app.text)
app.button[0].click().run()
assert app.session_state['revision'] == 0 and not app.session_state['results']
app.chat_input[0].set_value('What about opened items?').run()
assert app.session_state['results'][-1]['status'] == 'clarification_required'
app.chat_input[0].set_value('warranty').run()
assert app.session_state['results'][-1]['status'] == 'insufficient_evidence'
assert not app.exception
print('Streamlit AppTest passed: conversation, follow-up, reset, clarification, missing evidence.')
