# AI explanations

A separate AI model describes a decision after it was made. A LangGraph workflow
asks for a fixed structure, checks that cited fields exist in the input, and
retries once if they do not.

## What it does not show

- It is not the original system's reasoning.
- The text is not independently verified; only the cited field names are checked.
- It does not show that a decision was correct or fair.

## Data sent to OpenAI

Decision type, input data, output data and the reported explanation. Use only
made-up data unless you have permission to share real data.

## Setup

Set `OPENAI_API_KEY` and `OPENAI_MODEL` in `backend/.env`.