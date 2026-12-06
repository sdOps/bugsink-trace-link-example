#!/bin/sh
# Creates the "shop" project in Bugsink and writes its DSN to .env
set -e

dsn=$(docker compose exec -T bugsink bugsink-manage shell -c "
from teams.models import Team
from projects.models import Project
team, _ = Team.objects.get_or_create(name='Example')
project, _ = Project.objects.get_or_create(name='shop', team=team)
print(project.dsn)
" 2>/dev/null | tail -1)

echo "SENTRY_DSN=$dsn" > .env
echo "Wrote .env with SENTRY_DSN=$dsn"
