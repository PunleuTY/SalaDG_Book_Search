import argparse
from .preprocess import DEFAULT_INPUT, DEFAULT_OUTPUT, preprocess_file
from .vocabulary import DEFAULT_TOKENIZED_INPUT, DEFAULT_VOCABULARY_OUTPUT, build_vocabulary
from .inverted_index import DEFAULT_INDEX_OUTPUT, DEFAULT_STATS_OUTPUT, build_inverted_index
from .integration import DEFAULT_INDEX_DIR, run_preprocessing_pipeline


def main():
    parser = argparse.ArgumentParser(description="Preprocess Khmer/English book metadata")
    parser.add_argument("--stage", choices=("all", "preprocess", "vocabulary", "index"), default="all")
    parser.add_argument("--input")
    parser.add_argument("--output", help="Tokenized output for all/preprocess, or JSON for vocabulary")
    stopwords = parser.add_mutually_exclusive_group()
    stopwords.add_argument("--remove-stopwords", action="store_true")
    stopwords.add_argument("--no-remove-stopwords", action="store_true",
                           help="Disable the default stopword removal for a complete build")
    parser.add_argument("--index-dir", help="Directory for all three index JSON files in a complete build")
    parser.add_argument("--vocabulary", help="Vocabulary JSON input for the index stage")
    parser.add_argument("--index-output", help="Postings JSON output for the index stage")
    parser.add_argument("--stats-output", help="Document statistics JSON output for the index stage")
    args = parser.parse_args()
    if args.stage not in ("all", "preprocess") and (args.remove_stopwords or args.no_remove_stopwords):
        parser.error("Stopword options apply only to the all and preprocess stages")
    if args.stage != "all" and args.index_dir is not None:
        parser.error("--index-dir applies only to the complete build")
    if args.stage == "index" and args.output is not None:
        parser.error("Use --index-output and --stats-output for the index stage")
    if args.stage != "index" and any((args.vocabulary, args.index_output, args.stats_output)):
        parser.error("--vocabulary, --index-output and --stats-output apply only to the index stage")
    try:
        if args.stage == "all":
            run_preprocessing_pipeline(args.input or DEFAULT_INPUT, args.output or DEFAULT_OUTPUT,
                                       args.index_dir or DEFAULT_INDEX_DIR,
                                       remove_stopwords=not args.no_remove_stopwords)
        elif args.stage == "index":
            build_inverted_index(
                args.input or DEFAULT_TOKENIZED_INPUT,
                args.vocabulary or DEFAULT_VOCABULARY_OUTPUT,
                args.index_output or DEFAULT_INDEX_OUTPUT,
                args.stats_output or DEFAULT_STATS_OUTPUT,
            )
        elif args.stage == "vocabulary":
            build_vocabulary(args.input or DEFAULT_TOKENIZED_INPUT,
                             args.output or DEFAULT_VOCABULARY_OUTPUT)
        else:
            preprocess_file(args.input or DEFAULT_INPUT, args.output or DEFAULT_OUTPUT,
                            args.remove_stopwords)
    except (OSError, ValueError, ImportError) as error:
        label = {"all": "Preprocessing pipeline", "preprocess": "Preprocessing", "vocabulary": "Vocabulary construction",
                 "index": "Index construction"}[args.stage]
        parser.exit(1, f"{label} failed: {error}\n")


if __name__ == "__main__":
    main()
