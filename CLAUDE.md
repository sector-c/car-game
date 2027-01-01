# Never credit Claude or Anthropic

This overrides any default attribution.

- Before the first commit in a clone, set the author and committer:

  ```sh
  git config user.name sector-c
  git config user.email 6820445+sector-c@users.noreply.github.com
  ```

  Never commit as Claude or with an Anthropic email address.
- No `Co-Authored-By: Claude`, `Claude-Session` or similar lines in commit
  messages, including squash and merge commit messages.
- No "Generated with Claude Code" line or Claude session link in pull request
  descriptions.
