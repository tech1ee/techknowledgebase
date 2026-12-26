"""Local Streamlit quote browser. Fixture identity only; not an authenticated service."""
from pathlib import Path
import sys
import uuid
sys.path.insert(0, str(Path(__file__).resolve().parent))
import streamlit as st
from conversational_rag_lab import connect, create_session, ask
from document_qa_lab import publish

st.set_page_config(page_title='Policy evidence chat', page_icon='📖')
st.title('Policy evidence chat')
st.caption('Local teaching fixture · exact source quotations · no model generation')
db = connect()
try:
    if 'database' in st.session_state:
        db.deserialize(st.session_state.database)
    else:
        publish(db, 'shop-a', 'returns', b'fixture-policy-v1',
                ['Unopened return window: 30 days.\n\nOpened return window: 7 days.'], parser='fixture-v1')
        st.session_state.session = create_session(db, 'local-reader', 'shop-a')
        st.session_state.revision = 0
        st.session_state.results = []
    if st.button('Start a new conversation'):
        st.session_state.session = create_session(db, 'local-reader', 'shop-a')
        st.session_state.revision = 0
        st.session_state.results = []
    question = st.chat_input('Ask about the return window', max_chars=1000)
    if question:
        try:
            result = ask(db, 'local-reader', 'shop-a', st.session_state.session,
                         str(uuid.uuid4()), question, st.session_state.revision)
        except (ValueError, PermissionError):
            st.error('The turn could not be accepted. Start a new conversation and retry.')
        else:
            st.session_state.revision = result['revision']
            st.session_state.results.append(result)
    for result in st.session_state.results:
        with st.chat_message('user'):
            st.text(result['question'])
        with st.chat_message('assistant'):
            if result['status'] == 'clarification_required':
                st.write('Which policy topic do you mean? Ask about the return window first.')
            elif result['status'] == 'insufficient_evidence':
                st.write('No evidence fitted this request. Try a more specific question.')
            else:
                st.write('Retrieved source passages; relevance still needs your judgment.')
                for citation in result['citations']:
                    st.text(citation['quote'])
                    st.caption(f"{citation['document']} · revision {citation['revision']} · page {citation['page']}")
            if result['standalone']:
                with st.expander('Search used for this turn'):
                    st.text(result['standalone'])
    # SQLite connection stays on this script run's thread. The byte snapshot is
    # only for this tiny in-memory fixture, not a concurrent persistence design.
    st.session_state.database = db.serialize()
finally:
    db.close()
