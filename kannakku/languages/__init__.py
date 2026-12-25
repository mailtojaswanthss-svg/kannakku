"""The languages we added after English and Tamil, one file for each: what we understand, and what we say.

Speakers: correct or add words in the file of your language. Nothing else needs to change.
The words on the page are in static/more-words.js.
English and Tamil live in parser.py, notebook.py, replies.py and static/words.js.

In every file:
  SIGNS     maths words, by the names that parser.py uses. PHRASES are the same, for more than one word
  COMMANDS  words for commands, by the names that notebook.py uses
  REPLIES   what Kannakku says. Keep the parts in {curly brackets}. Never say that a line is "correct"
"""

from kannakku.languages import hindi, kannada, malayalam, telugu

MORE = {"hi-IN": hindi, "te-IN": telugu, "ml-IN": malayalam, "kn-IN": kannada}


def command_words(name: str) -> set[str]:
    """The words for one kind of command, in all of these languages. Each has its own letters, so they never mix."""
    return {word for language in MORE.values() for word in language.COMMANDS.get(name, "").split()}
