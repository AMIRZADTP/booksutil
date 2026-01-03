import json
import os
import shutil
import sys
import logging
import argparse
import re

# Internal Defaults (Tier 3)
DEFAULT_CONFIG_PATH = 'settings.json'
DEFAULTS = {
    "json_path": 'file_name&title.json',
    "output_list_filename": 'book_list.txt',
    "output_dir": "outputs",
    "source_dir": "books",
    "log_file": 'app.log'
}


def setup_logging(log_file):
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, 'a', 'utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )


def load_config(config_path):
    """
    Loads configuration from a JSON file (Tier 2).
    Returns an empty dict if the file is missing or invalid.
    """
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Could not load config file {config_path}: {e}")
    return {}


def parse_arguments():
    """
    Parses command-line arguments (Tier 1).
    """
    parser = argparse.ArgumentParser(
        description="Organize a collection of digital books into a structured directory hierarchy."
    )
    parser.add_argument(
        '--config',
        default=DEFAULT_CONFIG_PATH,
        help=f'Path to the configuration JSON file (default: {DEFAULT_CONFIG_PATH})'
    )
    parser.add_argument(
        '--json_path',
        help='Path to the JSON metadata file'
    )
    parser.add_argument(
        '--source_dir',
        help='Directory containing source book files'
    )
    parser.add_argument(
        '--output_dir',
        help='Directory to create output folders'
    )
    return parser.parse_args()


def get_final_config():
    """
    Resolves configuration using the hierarchy: CLI > Config File > Defaults.
    """
    args = parse_arguments()
    file_config = load_config(args.config)

    final_config = DEFAULTS.copy()

    # Apply file config (overrides defaults)
    for key in final_config:
        if key in file_config:
            final_config[key] = file_config[key]

    # Apply CLI args (overrides file config and defaults)
    # We only override if the user explicitly provided the argument
    # (Checking if the arg is not None)
    arg_map = {
        "json_path": args.json_path,
        "source_dir": args.source_dir,
        "output_dir": args.output_dir
    }

    for key, val in arg_map.items():
        if val is not None:
            final_config[key] = val

    return final_config, args.config


def process_book_data(file_path):
    logging.info(f"Reading and processing book data from: {file_path}")
    try:
        with open(file_path, 'r', encoding='utf-8') as opened_file:
            book_list = json.load(opened_file)
    except FileNotFoundError:
        logging.error(f"Input file not found: {file_path}")
        raise
    except json.JSONDecodeError:
        logging.error(f"Could not decode JSON from: {file_path}")
        raise

    book_list.sort(key=lambda x: x.get('title', '').lower())
    logging.info("Book list sorted successfully.")

    indexed_book_list = []
    for i, item in enumerate(book_list, 1):
        new_item = {
            'index': i,
            'title': item.get('title'),
            'file_name': item.get('file_name')
        }
        indexed_book_list.append(new_item)
    logging.info(f"Indexing complete. {len(indexed_book_list)} books indexed.")
    return indexed_book_list


def create_output_files(book_list, config):
    output_dir = config['output_dir']
    source_dir = config['source_dir']
    list_filename = config['output_list_filename']

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        logging.info(f"Output directory created: {output_dir}")

    for book in book_list:
        title = book.get("title", "Untitled")
        index = book.get("index")
        file_name = book.get("file_name")

        # Sanitization using Allowlist (Regex) - mastered pattern
        clean_title = re.sub(r'[^\w\s-]', '', title)
        clean_title = " ".join(clean_title.split()).strip()

        folder_name = f"{index}. {clean_title}"
        folder_path = os.path.join(output_dir, folder_name)

        if not os.path.exists(folder_path):
            os.makedirs(folder_path)

        if file_name:
            source_file = os.path.join(source_dir, file_name)
            dest_file = os.path.join(folder_path, file_name)
            if os.path.exists(source_file):
                if not os.path.exists(dest_file):
                    shutil.copy(source_file, folder_path)
                    logging.info(f"Copied '{file_name}' to '{folder_path}'")
                else:
                    logging.info(f"Skipped '{file_name}' (already exists in '{folder_path}')")
            else:
                logging.warning(
                    f"Source file not found for book '{title}': {source_file}")

    final_list_path = os.path.join(output_dir, list_filename)
    logging.info(f"Creating final book list at: {final_list_path}")
    with open(final_list_path, 'w', encoding='utf-8') as written_file:
        json_string = json.dumps(book_list, indent=4, ensure_ascii=False)
        written_file.write(json_string)
    logging.info("Final book list file created successfully.")


def main():
    if sys.stdout.encoding != 'utf-8':
        sys.stdout.reconfigure(encoding='utf-8')

    # Resolve configuration first to know which log file to use
    config, config_source = get_final_config()

    setup_logging(config['log_file'])
    logging.info("Starting the book processing script.")
    logging.info(f"Active Configuration Source: {config_source}")
    logging.info(f"Final Configuration: {config}")

    try:
        indexed_books = process_book_data(config['json_path'])
        create_output_files(indexed_books, config)
        logging.info("Script finished successfully.")
    except Exception as e:
        logging.critical(
            f"A critical error occurred, and the program had to stop: {e}")


if __name__ == "__main__":
    main()
