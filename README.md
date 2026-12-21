# Kaggle MCP server for Claude

A local [MCP](https://modelcontextprotocol.io) server that lets Claude (Claude Code, Claude Desktop, or any MCP client) work with Kaggle via the official `kaggle` API: search, read, download data and submit to competitions.

## Tools

| Tool | What it does |
| --- | --- |
| `kaggle_whoami` | Check the connection and show the signed-in user |
| `search_datasets` | Search datasets (sort, file type, owner filters) |
| `list_dataset_files` | List files in a dataset (`owner/slug`) |
| `download_dataset` | Download a dataset or one of its files, auto-unzipped |
| `search_competitions` | Search competitions (category, sort, `entered` group) |
| `list_competition_files` | List a competition's data files |
| `download_competition` | Download competition data, auto-unzipped |
| `competition_leaderboard` | Top of the public leaderboard |
| `list_submissions` | Your submissions with status and scores |
| `submit_to_competition` | Upload a prediction file with a message |
| `list_downloaded` | Files already downloaded locally |
| `read_data_file` | Preview CSV/TSV/Parquet/JSON/Excel: shape, dtypes, nulls, head, stats |

Downloads go to `~/kaggle-data` (override with the `KAGGLE_MCP_DATA_DIR` env var).

## Layout

```
server.py                  # creates the MCP server and registers every tool
kaggle_tools/
  __init__.py              # TOOLS list
  _common.py               # shared auth, error handling and formatting
  kaggle_whoami.py         # one file per tool, named after the tool
  search_datasets.py
  ...
```

To add a tool, create `kaggle_tools/<tool_name>.py` with a function of the same name (its docstring becomes the tool description), then add it to `TOOLS` in `kaggle_tools/__init__.py`.

## Setup

1. Install dependencies (Python 3.10+):

   ```bash
   pip install -r requirements.txt
   ```

2. Authenticate with Kaggle, either:
   - `python -m kaggle auth login` (browser sign-in), or
   - create a token at <https://www.kaggle.com/settings/api> and save it to `~/.kaggle/access_token`, or set `KAGGLE_API_TOKEN`.

3. Register the server with Claude Code:

   ```bash
   claude mcp add --scope user kaggle -- python /path/to/server.py
   ```

   Or add it by hand to `~/.claude.json` (Claude Code) or `claude_desktop_config.json` (Claude Desktop):

   ```json
   {
     "mcpServers": {
       "kaggle": {
         "command": "python",
         "args": ["/path/to/server.py"],
         "env": { "KAGGLE_MCP_DATA_DIR": "/path/to/kaggle-data" }
       }
     }
   }
   ```

4. Start a new Claude session and ask, for example: *"Download the Titanic competition data and show me what's in it."*

## Notes

- For competitions, join and accept the rules on kaggle.com before downloading or submitting; otherwise Kaggle's error is passed back to Claude.
- Each `submit_to_competition` call uses one of your daily submissions. Leave it off your auto-allow list so Claude asks before submitting.
- Works with the `mcp` SDK 1.x (`FastMCP`) and 2.x (`MCPServer`).
