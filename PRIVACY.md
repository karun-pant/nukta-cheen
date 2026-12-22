# Privacy

Nukta Cheen runs on your computer. It does not create an account, and it does not send paper text, notes, or reading history to a Nukta Cheen server.

## What stays on your machine

When you read a paper, the plugin stores:

- the converted paper text
- the saved understanding, if you ask to keep a note
- tutor questions and answers
- explanation patterns learned from summary feedback

Those files are kept in `~/.local/share/nukta-cheen` unless `NUKTA_DATA_DIR` is set.

## What the first start downloads

The first time the plugin starts, it may download Python packages from PyPI, including `xberg` and `mcp`, into `~/.local/share/nukta-cheen/venv`. That download is the package install. It does not upload the paper.

## What the host sees

Cursor or Claude reads the paper text through the plugin tools so the host model can answer. That host's own privacy policy covers what the model provider does with the conversation.

## Contact

Questions about this plugin can go to the repository: https://github.com/karun-pant/nukta-cheen
