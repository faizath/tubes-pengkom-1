FROM library/python:3.13-slim-bookworm

# The build-essential/libpq/cairo/pango layers the old image carried were there for
# psycopg2 and Pillow. Neither is a dependency any more, and everything in the lock
# file ships a wheel, so nothing needs a compiler.
RUN apt-get update \
    # Translations dependencies
    && apt-get install -y gettext \
    # cleaning up unused files
    && apt-get purge -y --auto-remove -o APT::AutoRemove::RecommendsImportant=false \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir pdm

RUN mkdir -p /usr/src/app
WORKDIR /usr/src/app

COPY pyproject.toml pdm.lock /usr/src/app/
RUN pdm install --check --prod --no-editable

COPY . /usr/src/app

ENV PATH="/usr/src/app/.venv/bin:$PATH"

EXPOSE 80

CMD ["sh", "./runserver.sh"]
