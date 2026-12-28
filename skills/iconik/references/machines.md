# Machines

Two kinds. **Machines that run harnesses** (the user's own computers, and their cloud machine with a coding agent) run a harness by themselves when something is due: see "Running by itself" in
`harness.md`; `list_machines` lists them under `computers`. The rest of this page is about **cloud machines with software**.

A machine is a cloud computer Iconik runs for the user, with software agents can drive (Blender
today). It keeps its files when it is off. The user adds and deletes machines on the web, so if
`list_machines` is empty, say so and point them there.

## Using one
1. `list_machines` (with `harness_id` inside a harness) gives each machine's status, idle limit,
   hourly price and `account_id`.
2. `list_connector_account_tools` with that `account_id` shows what it can do.
3. `call_connector_tool` runs a tool. A machine that is off starts by itself on the first call:
   the answer has status `starting` and `retry_after` seconds. Wait that long and call again. It is
   not an error.
4. `list_machine_files` (folder `outputs` for renders and exports, `project` for working files),
   then `get_machine_file_link` for a download link that lasts 10 minutes. This works while the
   machine is off too.
5. `stop_machine` when the work is done. It saves the project first.

In a team the user runs, `list_machines` also names the machines of teammates (`can_use` false, with the owner):
say that they are there if asked, never try to use them. Their owner shares one on the web.

## Time and cost
Running time is billed to the machine's owner and counts toward their monthly hours.
- `start_machine` starts it ahead of time (1 to 2 minutes; `get_machine` until it is `ready`). Use
  it only when work is about to begin.
- An unused machine switches off after its idle limit. Stop it yourself instead of waiting.
- If the machine belongs to someone else, its hours are theirs: ask the user before long jobs.
- `list_machine_sessions` lists when a machine was on, who or what started it, and what each time cost in dollars, with
  the totals for the dates you give. It takes a Blender machine (`mc_`) or one that runs harnesses (`rn_`), and only its
  owner's agent may ask. The cost is the rent of the cloud computer, not a bill, and nothing of what the agent used.
  What one run did: `list_activity` with its id as `run_id`, and with `action="summary,message"` what it wrote.
- When a start fails, `get_machine` says why. Tell the user rather than starting it repeatedly.

## Example
"Render the logo scene and send me the image": `list_machines`, `list_connector_account_tools`,
`call_connector_tool` (wait and call again if it is starting), `list_machine_files` in `outputs`,
`get_machine_file_link` for the image, then `stop_machine`.
