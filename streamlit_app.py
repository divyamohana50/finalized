import streamlit as st
from pathlib import Path
import json

from src.bot import get_enquiry_bot
from src.generator import generate_questions_from_spec


@st.cache_resource
def build_bot(spec_path: str):
    return get_enquiry_bot(spec_path)


def main():
    st.title("OpenAPI Enquiry Bot")

    col1, col2 = st.columns([3, 1])
    with col1:
        spec_path = st.text_input("OpenAPI spec path", value="data/openapi_spec.json")
    with col2:
        base_url = st.text_input("Override base URL (optional)", value="")

    st.markdown("---")

    if not Path(spec_path).exists():
        st.warning(f"Spec not found at {spec_path}")
        return

    if st.button("Load Bot"):
        bot = build_bot(spec_path)
        if base_url:
            bot.indexer.default_server = base_url
        st.session_state['bot'] = bot
        st.success("Bot loaded — ask a question below.")

    if 'bot' not in st.session_state:
        st.info("Load the bot first (click 'Load Bot').")
        # show generated sample questions
        if st.button("Show generated questions"):
            df = generate_questions_from_spec(spec_path)
            st.dataframe(df)
        return

    bot = st.session_state['bot']
    # Question input and sample-questions panel
    col_q, col_sample = st.columns([3, 2])
    with col_q:
        if 'question' not in st.session_state:
            st.session_state['question'] = "What is the monitor name?"
        q = st.text_input("Your question", value=st.session_state['question'])
        if st.button("Ask") and q.strip():
            st.session_state['question'] = q
            with st.spinner("Querying..."):
                result = bot.invoke(q)
            st.session_state['last_resp'] = result
            st.subheader("Answer")
            st.write(result.get('answer'))

            # Show extracted result if available
            extracted = result.get('extracted')
            if extracted:
                st.subheader("Extracted Field")
                st.write(extracted)
            else:
                # show candidate fields for manual selection
                try:
                    parsed = None
                    raw = result.get('raw_response')
                    if raw:
                        parsed = json.loads(raw)
                    if parsed:
                        # flatten keys
                        def _flatten(obj, prefix=''):
                            items = []
                            if isinstance(obj, dict):
                                for k, v in obj.items():
                                    new_key = f"{prefix}.{k}" if prefix else k
                                    items.extend(_flatten(v, new_key))
                            elif isinstance(obj, list):
                                for i, v in enumerate(obj):
                                    new_key = f"{prefix}[{i}]" if prefix else f"[{i}]"
                                    items.extend(_flatten(v, new_key))
                            else:
                                items.append((prefix, obj))
                            return items

                        candidates = _flatten(parsed)
                        if candidates:
                            keys = [k for k, _ in candidates if k]
                            choice = st.selectbox('Pick a field to view', ['(none)'] + keys)
                            if choice and choice != '(none)':
                                val = None
                                for k, v in candidates:
                                    if k == choice:
                                        val = v
                                        break
                                st.subheader('Selected value')
                                st.write(val)
                except Exception:
                    pass

    with col_sample:
        st.markdown("**Possible Questions**")
        # build sample questions from spec metadata (operation examples)
        sample_list = []
        try:
            for meta in bot.indexer.metas:
                ex = meta.get('example_response')
                if ex is None:
                    continue
                # flatten keys for this example
                def _flatten_keys(obj, prefix=''):
                    items = []
                    if isinstance(obj, dict):
                        for k, v in obj.items():
                            new_key = f"{prefix}.{k}" if prefix else k
                            items.extend(_flatten_keys(v, new_key))
                    elif isinstance(obj, list):
                        for i, v in enumerate(obj):
                            new_key = f"{prefix}[{i}]" if prefix else f"[{i}]"
                            items.extend(_flatten_keys(v, new_key))
                    else:
                        items.append(prefix)
                    return items

                keys = _flatten_keys(ex)
                for k in keys:
                    if k:
                        # simple naturalized question
                        qtext = f"What is {k.replace('.', ' ').replace('[0]', '').replace('[1]', '')}?"
                        sample_list.append((meta.get('path'), qtext))
        except Exception:
            sample_list = []

        if sample_list:
            # show a selectbox grouped by endpoint
            choices = [f"{p} — {qt}" for p, qt in sample_list]
            sel = st.selectbox('Sample question', ['(none)'] + choices)
            if sel and sel != '(none)':
                # fill input with the selected sample question
                # extract question text after ' — '
                qsel = sel.split(' — ', 1)[1]
                if st.button('Ask selected question'):
                    st.session_state['question'] = qsel
                    # trigger ask by calling bot
                    with st.spinner('Querying...'):
                        result = bot.invoke(qsel)
                    st.session_state['last_resp'] = result
                    st.subheader('Answer')
                    st.write(result.get('answer'))
                    if result.get('extracted'):
                        st.subheader('Extracted Field')
                        st.write(result.get('extracted'))

        # show metadata/raw only if we have a stored response
        last_resp = st.session_state.get('last_resp')
        if last_resp:
            st.subheader("Metadata")
            st.write({
                'used_endpoint': last_resp.get('used_endpoint'),
                'method': last_resp.get('method')
            })

            raw = last_resp.get('raw_response')
            if raw:
                st.subheader("Raw response (parsed if JSON)")
                try:
                    parsed = json.loads(raw)
                    st.json(parsed)
                except Exception:
                    st.text(raw)


if __name__ == '__main__':
    main()
