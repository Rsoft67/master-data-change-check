# Master data change check

A sales colleague writes "please deactivate Bergmann Klinik and Jura Vision". An AI model turns the e-mail into changes to the customer file. This small check decides which changes can go through and which ones a person must read.

The model never writes to the file. It gives an account, a field, a new value and the exact words of the e-mail that ask for it. The rules in `check.py` then stop a change when:

- the account is not named in the e-mail, by number or by full name;
- the quoted words are not in the e-mail;
- the value is not allowed, or a city, postcode or company number is not in the e-mail;
- the Swiss company number has a wrong check digit;
- nothing would change, or two different values are asked for the same field.

It also lists the accounts named in the e-mail that the model never mentioned.

## Result

15 invented e-mails, 10 invented customers, model Qwen 2.5 7B on a GitHub runner (run of 31 December 2026).

| | Right | Wrong |
|---|---|---|
| Proposed by the model | 14 | 7 |
| Went through | 11 | 1 |
| Sent to a person | 3 | 6 |

- The wrong change that went through: "Bergmann Klinik may close next year. No action for now." The model closed the account. The account and the quote were real, so no rule could see it.
- For 3 e-mails the model gave no usable answer after three tries.
- In the other 12, it missed 6 of the 20 changes asked. The check pointed at the account for only 1 of them: a forgotten postcode on an account that also got another change is not seen.

So the check protects against wrong changes better than against forgotten ones. 15 e-mails are far too few to give a rate.

## Run it

```
pip install requests pytest
pytest -q
LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=qwen2.5:7b python run.py
```
