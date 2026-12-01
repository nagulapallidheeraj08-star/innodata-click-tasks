# Click task factory

Innodata AI Hackathon, Track 1: Coding Task Factory.

An automated pipeline that reads [pallets/click](https://github.com/pallets/click)
and generates Harbor feature tasks. A model drafts each specification, test file
and reference solution in separate calls. Code runs the checks that decide what
the pipeline accepts. Claude (Anthropic) then reviewed the accepted tasks.

Base commit: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (Click 8.5.1).

## The five tasks

Each is in `generated/<name>/`.

| Task | Area | Fail-to-pass | Pass-to-pass | Faults detected | Harbor run |
|---|---|---|---|---|---|
| duration-param-type | parameter types | 27 | 2435 | 12 of 12 | `runs/20261129-174035` |
| preserve-help-line-breaks | help formatting | 9 | 2437 | 9 of 12 | `runs/20261129-174035` |
| ranked-completion-result-policies | shell completion | 17 | 2442 | 11 of 12 | `runs/20261129-184648` |
| bad-parameter-value-suggestions | error reporting | 11 | 2436 | 11 of 12 | `runs/20261201-145112` |
| opt-in-output-chunk-recording | testing utilities | 6 | 2436 | 11 of 12 | `runs/20261201-154024` |

For each task the pipeline recorded `nop` reward 0.0 and `oracle` reward 1.0 in
3 trials each. "Faults detected" is mutation testing on a sample of up to 12
small faults put into the reference solution.

The files in `generated/` are identical to the candidates the pipeline packaged
inside the run folders. None was edited by hand.

## Requirements

- Linux (developed on Ubuntu)
- Python 3 (developed with 3.14.4)
- Git and Docker
- Harbor 0.25.x (developed with 0.25.0)
- OpenCode (developed with 2.1.4) with access to a model, only for generation
- Network access to build Docker images and to call the model. Tests run without
  network access and need no credentials.

## Set up

Install Git, Docker and Python 3, and make sure Docker is running. Then:

```bash
python3 -m venv ~/harbor-env
source ~/harbor-env/bin/activate
pip install "harbor==0.25.*"
```

## Check all five tasks

This needs no model:

```bash
bash validate_tasks.sh
```

It runs `nop` and `oracle` 3 times each for every task and ends with
`ALL 5 TASKS PASSED` or `CHECK FAILED`. Use `bash validate_tasks.sh 1` for one
trial each. Harbor logs are saved under `~/click-work/harbor-check/`.

## Check one task

From the repository root:

```bash
harbor run -p generated/duration-param-type -a nop    -k 3 -o ../harbor-out --no-delete -y
harbor run -p generated/duration-param-type -a oracle -k 3 -o ../harbor-out --no-delete -y
```

Expected: `nop` scores 0.0 and `oracle` scores 1.0. `--no-delete` keeps the
containers for inspection.

## Generate tasks

```bash
python3 pipeline/factory.py check-model --model PROVIDER/MODEL
python3 pipeline/factory.py prepare
python3 pipeline/factory.py run --model PROVIDER/MODEL --count 1 --areas testing,terminal
```

- `check-model` confirms that a large request reaches the model complete.
- `prepare` builds the Docker image and checks that no test fails on the base commit.
- `run` writes accepted tasks to `generated/` and all prompts, replies, failures,
  metrics and Harbor results to `runs/<time>/`.
- Areas: `testing`, `types`, `completion`, `terminal`, `files`, `help`, `errors`.
  Separate them with commas and no spaces.

Model output varies, so a new run will not recreate the same five tasks.

The pipeline's control flow can be checked without a model, Docker or Harbor:

```bash
pip install pytest==9.2.0
git clone https://github.com/pallets/click ../click-base
git -C ../click-base checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
python3 pipeline/selftest.py ../click-base
```

## How grading works

1. `tests/test.sh` restores Click's original tests from the base commit.
2. `tests/grade.py` runs the tests named in `fail_to_pass.json` and
   `pass_to_pass.json`.
3. The reward is 0.0 if any pass-to-pass test does not pass. Otherwise it is the
   share of fail-to-pass tests that pass.

`environment/Dockerfile` fetches only the base commit and does not copy the
task's tests or solution into the image.

## Repository layout

| Path | Contents |
|---|---|
| `generated/` | The five submitted tasks |
| `validate_tasks.sh` | Checks all submitted tasks in Harbor |
| `pipeline/` | Pipeline code, self-test, templates and [notes](pipeline/PIPELINE.md) |
| `runs/` | Evidence from every run, including failures and review notes |
| `TECHNICAL_EXPLANATION.md` | Design, validation results, failures and limitations |
| `archive/early-drafts/` | Earlier hand-directed drafts. **Not part of the submission** |

## Tools and models

| Tool or model | Use |
|---|---|
| `opencode/deepseek-v4.1-flash-free` | Drafted the specification, tests and reference solution of all five tasks |
| `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` | Tried in one run; created no task |
| NVIDIA-hosted GLM model | Tried during setup; did not work and created no task |
| OpenCode 2.1.4 | Runs the model calls |
| Claude (Anthropic) | Wrote the pipeline code, runner, templates and self-test; reviewed the generated tasks; wrote second solutions and edge-case probes; wrote or drafted the review notes and these documents; guided setup and Git steps; helped with early-draft prompts and presentation text; reviewed the early drafts and wrote some of their files |
| OpenCode with an earlier model whose name was not recorded | Early drafts now in the archive |
| Harbor 0.25.0, Docker, pytest 9.2.0, Git | Building and checking tasks |

No other AI tools were used.

## License

Tasks are built on Click, which uses the BSD-3-Clause license.
