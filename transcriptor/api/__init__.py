"""HTTP API: one router per domain. Each validates the request, calls the code in transcriptor and answers."""
from transcriptor.api import window
from transcriptor.api import system
from transcriptor.api import capture
from transcriptor.api import sessions
from transcriptor.api import analysis
from transcriptor.api import insights
from transcriptor.api import dictionary
from transcriptor.api import dictations
from transcriptor.api import calls
from transcriptor.api import preferences

ROUTERS = [window.router, system.router, capture.router, sessions.router, analysis.router, insights.router, dictionary.router, dictations.router, calls.router, preferences.router]
