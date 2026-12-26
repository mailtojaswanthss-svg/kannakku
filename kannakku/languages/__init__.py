"""The languages we added after English and Tamil, one file for each: what we understand, and what we say.

Speakers: correct or add words in the file of your language. Nothing else needs to change.
The words on the page are in static/more-words.js.
English and Tamil live in parser.py, notebook.py, replies.py and static/words.js.

In every file:
  SIGNS     maths words, by the names that parser.py uses. PHRASES are the same, for more than one word
  OUTSIDE   maths words that we can't do yet: other letters, squares, greater than and less than. ; is between two phrases
  COMMANDS  words for commands, by the names that notebook.py uses
            "side" is how the words for "side" begin: "2 sides" is not a number they worked with
            "mine" is "my", and any word that asks "is it right?" by itself
  ASKS      phrases of a student who is stuck. ; is between two phrases
  REPLIES   what Kannakku says. Keep the parts in {curly brackets}. Never say that a line is "correct"
"""

from kannakku.languages import bengali, gujarati, hindi, kannada, malayalam, marathi, odia, punjabi, telugu

# od-IN is Sarvam's name for Odia. Browsers say or-IN
MORE = {"hi-IN": hindi, "te-IN": telugu, "ml-IN": malayalam, "kn-IN": kannada, "bn-IN": bengali, "mr-IN": marathi,
        "gu-IN": gujarati, "pa-IN": punjabi, "od-IN": odia}


def command_words(name: str) -> set[str]:
    """The words for one kind of command, in all of these languages. Only Hindi and Marathi share letters, and a test keeps them apart."""
    return {word for language in MORE.values() for word in language.COMMANDS.get(name, "").split()}


def ask_phrases(name: str) -> list[str]:
    """The phrases for one kind of help, in all of these languages."""
    return [phrase for language in MORE.values() for phrase in language.ASKS.get(name, "").split(";") if phrase.strip()]
