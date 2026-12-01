FROM python:3.12-slim

# less is needed by the pager tests in Click's own test suite.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git less \
    && rm -rf /var/lib/apt/lists/*

# Fetch only the base commit, so no other upstream history is in the image.
WORKDIR /click
RUN git init -q . \
    && git remote add origin https://github.com/pallets/click.git \
    && git fetch -q --depth 1 origin cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
    && git checkout -q FETCH_HEAD

# pytest is pinned because the test IDs in the JSON lists can depend on it.
RUN pip install --no-cache-dir -e . pytest==9.2.0

# Never copy the task's tests/ or solution/ here. Harbor adds them when needed,
# so the agent being tested cannot read them while it works.
RUN mkdir -p /logs/verifier
