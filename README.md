# MASRESAGE - Weekly Masculinity Digest Agent

An intelligent Python agent that curates a weekly digest of high-quality articles on masculinity, male psychology, and gender research. Built with Claude AI for sophisticated content filtering and summarization.

## Features

- **Automated Source Aggregation**: Pulls from RSS feeds including think tanks (AEI, IFS, Brookings), Substacks (Rob Henderson, Scott Barry Kaufman), and Google Scholar alerts
- **AI-Powered Filtering**: Uses Claude to evaluate articles for relevance and intellectual rigor
- **Smart Summarization**: Generates concise summaries with thoughtful discussion prompts
- **Beautiful Email Design**: Clean, mobile-friendly HTML emails with theme-based color coding
- **State Management**: Tracks sent articles to avoid duplicates
- **Automated Scheduling**: Runs weekly via GitHub Actions

## Project Structure

```
masresage/
├── src/
│   ├── main.py              # Main orchestration script
│   ├── config.py            # Configuration management
│   ├── aggregator.py        # RSS feed aggregation
│   ├── filter.py            # Claude-powered filtering & ranking
│   ├── summarizer.py        # Article summarization
│   ├── email_sender.py      # Email delivery via Resend
│   └── state_manager.py     # State tracking
├── templates/
│   └── email_template.html  # Email HTML template
├── data/
│   └── state.json           # Sent articles tracking (auto-generated)
├── .github/
│   └── workflows/
│       └── weekly-digest.yml # GitHub Actions workflow
├── requirements.txt
├── pyproject.toml
├── .env.template
└── README.md
```

## Setup Instructions

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd MASRESAGE
```

### 2. Install Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy the template and fill in your credentials:

```bash
cp .env.template .env
```

Edit `.env` with your API keys:

```env
# API Keys
ANTHROPIC_API_KEY=sk-ant-...
RESEND_API_KEY=re_...

# Email Configuration
FROM_EMAIL=digest@yourdomain.com
TO_EMAIL=your-email@example.com

# Optional: Override defaults
MIN_ARTICLES=3
MAX_ARTICLES=5
DAYS_LOOKBACK=7
```

**Getting API Keys:**

- **Anthropic API Key**: Sign up at [console.anthropic.com](https://console.anthropic.com)
- **Resend API Key**: Sign up at [resend.com](https://resend.com) (free tier available)

### 4. Configure RSS Feeds (Optional)

Edit `src/config.py` to add/remove RSS feeds:

```python
RSS_FEEDS: List[Dict[str, str]] = [
    {
        "name": "Your Source",
        "url": "https://example.com/feed",
        "filter_keywords": ["masculinity", "men"],
    },
]
```

**Adding Google Scholar Alerts:**

1. Go to [Google Scholar](https://scholar.google.com)
2. Create alerts for terms like "masculinity psychology", "male identity"
3. Get the RSS feed URL from alert settings
4. Add to `RSS_FEEDS` in `config.py`

### 5. Test Locally

Run a dry-run to test without sending email:

```bash
cd src
python main.py --dry-run
```

Run a full test (will send email):

```bash
cd src
python main.py
```

**Testing Individual Modules:**

```bash
# Test aggregator
python aggregator.py

# Test filter
python filter.py

# Test summarizer
python summarizer.py

# Test email sender
python email_sender.py
```

### 6. Set Up GitHub Actions (Automated Weekly Runs)

#### Configure Repository Secrets

Go to your GitHub repository → Settings → Secrets and variables → Actions, and add:

- `ANTHROPIC_API_KEY`
- `RESEND_API_KEY`
- `FROM_EMAIL`
- `TO_EMAIL`

#### Enable GitHub Actions

The workflow file `.github/workflows/weekly-digest.yml` is already configured to run:

- **Automatically**: Every Sunday at 6 PM UTC
- **Manually**: Via the Actions tab in GitHub

To adjust the schedule, edit the cron expression in `weekly-digest.yml`:

```yaml
schedule:
  - cron: '0 18 * * 0'  # Sunday 6 PM UTC
```

**Cron Schedule Examples:**
- `0 18 * * 0` - Sunday 6 PM
- `0 9 * * 1` - Monday 9 AM
- `0 12 * * 5` - Friday 12 PM

## Usage

### Local Execution

```bash
# Full run (sends email)
python src/main.py

# Dry run (preview only)
python src/main.py --dry-run
```

### GitHub Actions

- **Automatic**: Runs on schedule (default: Sunday 6 PM UTC)
- **Manual**: Go to Actions tab → "Weekly Masculinity Digest" → "Run workflow"

## Configuration Options

Edit these in `.env` or `src/config.py`:

| Variable | Default | Description |
|----------|---------|-------------|
| `MIN_ARTICLES` | 3 | Minimum articles for sending digest |
| `MAX_ARTICLES` | 5 | Maximum articles per digest |
| `DAYS_LOOKBACK` | 7 | How many days back to search for articles |

## Content Curation Logic

### 1. Aggregation
- Fetches articles from all configured RSS feeds
- Filters by publication date (last N days)
- Applies keyword filtering per source

### 2. Filtering (Claude AI)
- **Relevance Score (0-10)**: How well it relates to masculinity/male psychology
- **Rigor Score (0-10)**: Academic citations, credentialed authors, data-driven
- Articles below 6/10 relevance are excluded

### 3. Ranking
- Sorts by combined relevance + rigor score
- Selects top N articles (configured by `MAX_ARTICLES`)

### 4. Summarization
- Generates 2-3 sentence summaries capturing core arguments
- Creates discussion prompts for conversational engagement
- Tags with themes: philosophy, psychology, policy, culture, education, fatherhood, relationships

### 5. State Management
- Tracks sent article URLs in `data/state.json`
- Prevents sending duplicate articles
- Auto-cleanup of old entries

## Email Design

The digest features:

- **Clean, minimalist design** inspired by academic journals
- **Mobile-responsive** layout
- **Theme-based color coding** for easy scanning
- **Discussion prompts** to encourage reflection
- **Plain text fallback** for accessibility

## Troubleshooting

### No Articles Found

- Check RSS feed URLs are valid
- Verify `DAYS_LOOKBACK` isn't too restrictive
- Ensure keyword filters aren't too narrow

### API Errors

- Verify API keys are correctly set in `.env`
- Check API rate limits/quotas
- Review Claude API status at [status.anthropic.com](https://status.anthropic.com)

### Email Not Sending

- Confirm Resend API key is valid
- Verify `FROM_EMAIL` domain is configured in Resend
- Check Resend dashboard for delivery logs

### GitHub Actions Failing

- Ensure all secrets are configured
- Check Actions logs for specific errors
- Verify `data/state.json` is not ignored by `.gitignore`

## Development

### Running Tests

```bash
# Test each module individually
cd src

python aggregator.py
python filter.py
python summarizer.py
python email_sender.py
python state_manager.py
```

### Code Formatting

```bash
pip install black ruff

black src/
ruff check src/
```

## Architecture Decisions

### Why Resend for Email?
- Simple API, generous free tier
- Excellent deliverability
- Easy HTML email handling
- Good documentation

### Why Simple JSON State?
- No external database required
- Works seamlessly with GitHub Actions
- Easy to inspect and debug
- Sufficient for this use case

### Why Claude for Filtering?
- Superior judgment of intellectual rigor
- Nuanced understanding of content quality
- Avoids purely keyword-based filtering
- Handles complex evaluation criteria

## Future Enhancements

Potential improvements:

- [ ] "From the archives" feature for low-content weeks
- [ ] Subscriber management (multiple recipients)
- [ ] Web archive of past digests
- [ ] Customizable email themes
- [ ] Analytics on open/click rates
- [ ] Integration with Notion/Obsidian for personal knowledge management

## License

MIT License - See LICENSE file for details

## Contributing

Contributions welcome! Please open an issue first to discuss proposed changes.

## Acknowledgments

Built with:
- [Claude AI](https://www.anthropic.com/claude) - Content filtering & summarization
- [Resend](https://resend.com) - Email delivery
- [feedparser](https://feedparser.readthedocs.io/) - RSS parsing
- [Beautiful Soup](https://www.crummy.com/software/BeautifulSoup/) - HTML parsing

---

**Questions or issues?** Open an issue on GitHub or contact the maintainer.
