from html import escape


def render_page(*, title: str, heading: str, body: str, extra_head: str = "") -> str:
    return f"""
<!doctype html>
<html>
  <head>
    <meta charset=\"utf-8\" />
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
    <title>{escape(title)}</title>
    <link rel=\"stylesheet\" href=\"/static/style.css\" />
    {extra_head}
  </head>
  <body>
    <main class=\"shell\">
      <h1>{escape(heading)}</h1>
      {body}
    </main>
  </body>
</html>
""".strip()
