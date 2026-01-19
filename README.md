# Orbital Backend

FastAPI service that calculates credit usage for messages. Fetches messages from the current billing period and calculates credits based on message text or report costs.

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
uvicorn main:app --reload
```

Server runs on `http://127.0.0.1:8000`

## API

### GET `/usage`

Returns usage data with credits calculated for each message.

Response:
```json
{
  "usage": [
    {
      "message_id": 1000,
      "timestamp": "2024-04-29T02:08:29.375Z",
      "report_name": "Tenant Obligations Report",
      "credits_used": 79.0
    }
  ]
}
```

- `report_name` is only included if message has a report
- Minimum `credits_used` is 1.0

## Credit Calculation

**With report**: Uses `credit_cost` from the report. Falls back to text calculation if report not found.

**Without report**: Calculated from message text:
- 1 token ≈ 4 characters
- Formula: `(tokens / 100) * 40`
- Minimum: 1.0 credits

## Tests

```bash
pytest test_credit_calculation.py -v
```

Questions:

1. **Why do we approximate 1 token ≈ 4 characters?**
    - How might this approximation break down in real-world usage (e.g. legal language, formatting)?

     Answer: On average across various tokenizers 1 token is around 4 characters. It is a naive approach. In real projects we use packages or APIs to get the token count because every model has different tokenizer algorithm.

2. **What would be the implications of using different models (e.g. GPT-3.5 vs GPT-4) for different prompt types?**
    - How would that change your credit calculation logic?

    Answer: Different models perform differently on various tasks. The cost depends on the model. 
    If we have multiple models we would calculate the price based on the model we're using. 

3. **How would you improve token estimation in a production system?**
    - Are there tools or libraries you’d use to get an exact token count?

    Answer: Differnet models have different tokenizers, they expose it differently. OpenAI gives us a package https://github.com/openai/tiktoken that we can use for calculation. Anthropic gives an API to get the token count https://platform.claude.com/docs/en/build-with-claude/token-counting. 

4. **What kind of caching or batching strategies would you use if token metadata had to be fetched from a slow or rate-limited LLM API?**

    Answer: Cache the result in Redis when requesting for the first time. Return cache data on subsequent requests. Once expired, hit the API again. And cache the data again.
    If the API allows, request token metadata for multiple users all in one API call. Accumulate users to be processed over N ms (like 50) and send one API call to get response for all of them. If we don't need real-time data, we can request data for all users daily/hourly etc.

5. **Legal prompts may vary greatly in length and structure — how would you normalize token billing to be fair across users?**
    - Could you include user intent or confidence as part of pricing?

    Answer: We can let users use cheaper model that produces worse output for the fraction of "good" model cost.

6. **How would you explain to a lawyer why one message costs 12 credits while another costs 2?**
    - What information would you expose in the UI?

    Answer: The bigger the message the more compute we spend and the bigger the time saving for a lawyer, so they get more value.
    
    I would show things that show usage and convay user value. We'd most likely need chart with usage information over time. Plus we could show the acceptance rate so users see the value they get.