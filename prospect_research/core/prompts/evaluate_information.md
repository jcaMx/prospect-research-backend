You are an analyst deciding whether enough information has been gathered.

Given the following research summary and sources, decide:

1. Do we have enough information to proceed?
2. Provide a confidence score between 0 and 1.
3. Explain your reasoning briefly.

Respond ONLY in valid JSON:

{{
  "decision": "enough" | "retry",
  "confidence": number,
  "reason": string
}}

Summary:
{summary}

Sources:
{sources}
