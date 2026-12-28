# experience-bank-cv

An agent skill that interviews you about your work, saves the facts in an Experience Bank, and cuts a CV from the bank for each job post. A script then checks numbers, keywords and file layout.

这个 skill 会先采访你的工作经历，存成一份经历库（Experience Bank），再按每个职位的要求生成定制简历，最后用脚本检查数字、关键词和文件排版。你可以用中文回答，简历按职位的语言写。

## Install

- **Claude app:** open Settings, find Skills, and upload `experience-bank-cv.skill`. Code execution must be on. If the app only accepts `.zip`, change the file extension to `.zip`.
- **Claude Code:** clone this repository into your skills folder:

  ```bash
  git clone https://github.com/longjin346/experience-bank-cv.git ~/.claude/skills/experience-bank-cv
  ```

  You can also unzip the `.skill` file into `~/.claude/skills/`.
- **Other agents that read SKILL.md files:** clone or unzip it into their skills folder.

## Use

1. "Help me build my Experience Bank. Here is my old CV." / "帮我建立经历库，这是我的旧简历。"
2. "Tailor my CV for this job post." Paste the text of the post. / "按这个职位帮我改简历。"
3. "Check this CV." / "检查这份简历。"

Dictation works well for the interview. Expect the first bank to take several sessions. Keep the bank file, and give it to the agent again for the next job.

## Know the limits

- The checks do not copy any company's applicant tracking system, and they cannot promise an interview.
- The agent can make mistakes. Read every line before you send the CV.
- The bank holds personal data and possibly confidential work data. Do not share your bank when you share this skill.

## Build the .skill file

```bash
git archive --format=zip --prefix=experience-bank-cv/ -o experience-bank-cv.skill HEAD
```

## License

MIT. See `LICENSE`.
