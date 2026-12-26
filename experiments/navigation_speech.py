"""Optional live synthetic navigation check. Does not save any audio."""
import argparse

from kannakku import navigation, sarvam


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True, help="Spend Sarvam credits")
    parser.parse_args()
    tests = [
        ("en-IN", "Start", "start"), ("en-IN", "Begin", "start"), ("en-IN", "Let's begin", "start"),
        ("en-IN", "Open Kannakku", "start"), ("en-IN", "Tamil", "ta-IN"), ("ta-IN", "தொடங்கு", "start"),
        ("ta-IN", "தமிழ்", "ta-IN"), ("ta-IN", "அடுத்த விருப்பம்", "next"),
        ("ta-IN", "ஸ்டார்ட் பண்ணுங்க", "start"), ("ta-IN", "ஹோம் போ", "home"),
        ("en-IN", "Where am I?", "where"), ("en-IN", "Read available options", "options"),
        ("en-IN", "select this", "select"), ("en-IN", "previous option", "previous"),
        ("en-IN", "go back", "back"),
    ]
    passed = 0
    for language, phrase, expected in tests:
        try:
            clip = sarvam.speak(phrase, language)
            heard = sarvam.transcribe(clip, "nav.wav", language, "codemix")
            actual = navigation.navigate(heard, "home", [], lambda: True)  # no model fallback
            print(phrase, heard, actual, expected == actual)
            passed += expected == actual
        except sarvam.SarvamError:
            print(phrase, "service error")
    print(passed, "/", len(tests))


if __name__ == "__main__":
    main()
