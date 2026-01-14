import argparse
import json
from src.bot import get_enquiry_bot


def pretty_print_response(resp: dict):
    print("--- Enquiry Bot Response ---")
    print(f"Used endpoint: {resp.get('used_endpoint')}")
    print(f"Method: {resp.get('method')}")
    print(f"Answer: {resp.get('answer')}")
    raw = resp.get('raw_response')
    if raw:
        try:
            parsed = json.loads(raw)
            print("Raw response (JSON):")
            print(json.dumps(parsed, indent=2)[:1000])
        except Exception:
            print("Raw response (text):")
            print(str(raw)[:1000])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--spec', default='data/openapi_spec.json')
    parser.add_argument('--ask', help='One-shot question to ask the bot and exit')
    args = parser.parse_args()

    bot = get_enquiry_bot(args.spec)

    if args.ask:
        resp = bot.invoke(args.ask)
        pretty_print_response(resp)
        return

    print("Interactive Enquiry Bot. Type 'exit' or Ctrl-C to quit.")
    while True:
        try:
            q = input('\nYou: ').strip()
            if not q:
                continue
            if q.lower() in ('exit', 'quit'):
                break
            resp = bot.invoke(q)
            pretty_print_response(resp)
        except KeyboardInterrupt:
            print('\nGoodbye!')
            break


if __name__ == '__main__':
    main()
