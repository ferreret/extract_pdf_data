import os
import sys
import argparse
import concurrent.futures
import datetime
from typing import List, Optional, Callable, Dict, Any, Union

from dotenv import load_dotenv

# Load environment variables before importing other modules
load_dotenv()

from src.config.settings import (
    INPUT_DIRECTORY,
    GENAI_MODELS,
    REQUESTY_MODELS,
    MAX_WORKERS,
    GENAI_PRICING,
)
from src.utils.logger import get_logger, info, warning, error
from src.processors.genai_processor import process_with_genai
from src.processors.requesty_processor import process_with_requesty

# Get a logger instance for this module
logger = get_logger(__name__)

# Processing options constants
GENAI_OPTION = "genai"
REQUESTY_OPTION = "requesty"
PROCESSING_OPTIONS = {
    "1": GENAI_OPTION,
    "2": REQUESTY_OPTION,
    GENAI_OPTION: GENAI_OPTION,
    REQUESTY_OPTION: REQUESTY_OPTION,
}


def demonstrate_logging():
    """Demonstrate the logging module functionality."""
    # Basic logging with different levels
    logger.debug("This is a debug message")
    logger.info("This is an info message")
    logger.warning("This is a warning message")
    logger.error("This is an error message")
    logger.critical("This is a critical message")

    # Logging with custom context
    logger.info(
        "Processing user request", context={"user_id": 12345, "action": "login"}
    )

    # Using the convenience functions
    info("Using the convenience function")
    warning("This is a warning from convenience function")

    # Demonstrate runtime log level change
    print("\n--- Changing log level to WARNING ---")
    from src.utils.logger import set_level

    set_level("WARNING")
    logger.debug("This debug message won't appear")
    logger.info("This info message won't appear")
    logger.warning("This warning message will appear")
    logger.error("This error message will appear")

    # Reset log level
    set_level("DEBUG")

    # Demonstrate exception logging
    try:
        result = 1 / 0
    except Exception as e:
        logger.exception("An exception occurred during division")


def get_processing_function(
    choice: str,
) -> Callable[[str, str, bool, bool], Dict[str, Any]]:
    """Get the appropriate processing function based on the choice.

    Args:
        choice: The processing choice (genai or requesty).

    Returns:
        The processing function to use.

    Raises:
        ValueError: If the choice is not valid.
    """
    processing_functions = {
        GENAI_OPTION: process_with_genai,
        REQUESTY_OPTION: process_with_requesty,
    }

    if choice not in processing_functions:
        raise ValueError(f"Invalid processing choice: {choice}")

    return processing_functions[choice]


def find_pdf_files(directory: str) -> List[str]:
    """Find all PDF files in the specified directory.

    Args:
        directory: Path to the directory to search.

    Returns:
        List of PDF filenames found in the directory.

    Raises:
        OSError: If there's an error accessing the directory.
    """
    try:
        pdf_files = [
            filename
            for filename in os.listdir(directory)
            if filename.lower().endswith(".pdf")
        ]
        return pdf_files
    except OSError as e:
        raise OSError(f"Error accessing input directory '{directory}': {e}")


def validate_and_normalize_choice(choice: Optional[str]) -> str:
    """Validate and normalize the processing choice.

    Args:
        choice: The user's choice (can be None, "1", "2", "genai", or "requesty").

    Returns:
        The normalized choice ("genai" or "requesty").

    Raises:
        ValueError: If the choice is invalid.
    """
    if choice is None:
        raise ValueError("Choice cannot be None")

    normalized_choice = PROCESSING_OPTIONS.get(choice.lower())
    if normalized_choice is None:
        raise ValueError(f"Invalid choice: {choice}. Must be 1, 2, genai, or requesty.")

    return normalized_choice


def get_bbox_choice() -> bool:
    """Prompt the user to select whether to include bounding boxes for tests.

    Returns:
        True if bounding boxes should be included, False otherwise.
    """
    while True:
        try:
            choice_input = (
                input("\nInclude bounding boxes for tests? (y/n) [n]: ").strip().lower()
            )
            if choice_input in ["", "n", "no"]:
                return False
            if choice_input in ["y", "yes"]:
                return True
            warning("Invalid choice. Please enter 'y' or 'n'.")
        except EOFError:
            error("No input received. Exiting program.")
            sys.exit(1)


def get_streaming_choice() -> bool:
    """Prompt the user to select streaming or non-streaming mode.

    Returns:
        True if streaming is selected, False otherwise.
    """
    while True:
        try:
            choice_input = input("\nEnable streaming (y/n)? [y]: ").strip().lower()
            if choice_input in ["", "y", "yes"]:
                return True
            if choice_input in ["n", "no"]:
                return False
            warning("Invalid choice. Please enter 'y' or 'n'.")
        except EOFError:
            error("No input received. Exiting program.")
            sys.exit(1)


def get_concurrency_choice() -> bool:
    """Prompt the user to select concurrent execution.

    Returns:
        True if concurrency is selected, False otherwise.
    """
    while True:
        try:
            choice_input = (
                input("\nEnable concurrent execution (y/n)? [n]: ").strip().lower()
            )
            if choice_input in ["", "n", "no"]:
                return False
            if choice_input in ["y", "yes"]:
                return True
            warning("Invalid choice. Please enter 'y' or 'n'.")
        except EOFError:
            error("No input received. Exiting program.")
            sys.exit(1)


def get_user_choice() -> str:
    """Prompt the user to select a processing option.

    Returns:
        The user's choice ("genai" or "requesty").
    """
    while True:
        print("\nSelect processing option:")
        print("1. genai")
        print("2. requesty")
        try:
            choice_input = input("Enter your choice (1 or 2): ").strip()
        except EOFError:
            error("No input received. Exiting program.")
            sys.exit(1)

        try:
            return validate_and_normalize_choice(choice_input)
        except ValueError:
            warning("Invalid choice. Please enter 1 or 2.")


def show_model_selection_menu(models: dict, option_name: str) -> str:
    """Display a menu of available AI models and get user selection.

    Args:
        models: Dictionary of available models.
        option_name: Name of the processing option (genai or requesty).

    Returns:
        The selected model name.

    Raises:
        SystemExit: If user interrupts the input process.
    """
    print(f"\nSelect AI model for {option_name} processing:")
    for key, model in models.items():
        print(f"{key}. {model}")

    while True:
        try:
            choice_input = input("Enter your choice (1-5): ").strip()
            if choice_input.lower() in ["exit", "quit"]:
                logger.info(f"User chose to exit the model selection for {option_name}")
                sys.exit(0)

            if choice_input in models:
                selected_model = models[choice_input]
                logger.info(f"User selected model for {option_name}: {selected_model}")
                print(f"Selected model: {selected_model}")
                return selected_model
            else:
                warning("Invalid choice. Please enter a number between 1 and 5.")
        except EOFError:
            error("No input received. Exiting program.")
            sys.exit(1)
        except KeyboardInterrupt:
            logger.info(f"User interrupted the model selection for {option_name}")
            sys.exit(0)


def calculate_genai_cost(model: str, input_tokens: int, output_tokens: int) -> str:
    """Calculate the cost for GenAI models.

    Args:
        model: The model name.
        input_tokens: Number of input tokens.
        output_tokens: Number of output tokens.

    Returns:
        The calculated cost as a string, or "N/A" if model not found.
    """
    if model not in GENAI_PRICING:
        info(
            f"Model '{model}' not found in GENAI_PRICING keys: {list(GENAI_PRICING.keys())}"
        )
        return "N/A"

    pricing = GENAI_PRICING[model]
    cost = 0.0

    if model == "gemini-3-pro-preview":
        # Simplified logic: assuming request size dictates the pricing tier for the whole request
        if input_tokens <= 200000:
            input_price = pricing["input_le_200k"]
            output_price = pricing["output_le_200k"]
        else:
            input_price = pricing["input_gt_200k"]
            output_price = pricing["output_gt_200k"]

        cost = (input_tokens / 1_000_000 * input_price) + (
            output_tokens / 1_000_000 * output_price
        )

    elif model == "gemini-flash-latest":
        cost = (input_tokens / 1_000_000 * pricing["input"]) + (
            output_tokens / 1_000_000 * pricing["output"]
        )

    return f"{cost:.6f}"


def log_cost(
    filename: str,
    processor: str,
    model: str,
    cost: str,
    duration: Optional[float] = None,
) -> None:
    """Log the processing cost and duration to a file.

    Args:
        filename: Name of the processed file.
        processor: Processor used (genai or requesty).
        model: Model used.
        cost: Cost of the processing.
        duration: Processing duration in seconds.
    """
    try:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        duration_str = f"{duration:.2f}s" if duration is not None else "N/A"
        log_entry = f"{timestamp} | {filename} | {processor} | {model} | {cost} | {duration_str}\n"
        with open("processing_costs.log", "a", encoding="utf-8") as log_file:
            log_file.write(log_entry)
        info(f"Cost logged: {cost}, Duration: {duration_str}")
    except Exception as e:
        error(f"Failed to log cost: {str(e)}")


def process_pdf_files(
    choice: str,
    model: str,
    streaming: bool = True,
    is_concurrent: bool = False,
    include_bboxes: bool = False,
) -> None:
    """Process all PDF files in the input directory using the specified method.

    Args:
        choice: The processing method to use ("genai" or "requesty").
        model: The selected AI model to use for processing.
        streaming: Whether to use streaming for API responses.
        streaming: Whether to use streaming for API responses.
        is_concurrent: Whether to use concurrent execution.
        include_bboxes: Whether to include bounding boxes for tests.
    """
    try:
        pdf_files = find_pdf_files(INPUT_DIRECTORY)

        if not pdf_files:
            warning(f"No PDF files found in '{INPUT_DIRECTORY}'")
            return

        info(f"Found {len(pdf_files)} PDF file(s) to process")

        # Get the appropriate processing function
        process_function = get_processing_function(choice)

        if is_concurrent:
            info(f"Starting concurrent execution with {MAX_WORKERS} workers")
            with concurrent.futures.ThreadPoolExecutor(
                max_workers=MAX_WORKERS
            ) as executor:
                # Create a list of futures
                futures = []
                for pdf_file in pdf_files:
                    pdf_path = os.path.join(INPUT_DIRECTORY, pdf_file)
                    # Submit task to executor. Note: streaming is forced to False for concurrent execution usually,
                    # but we pass the value provided (which should be False from start_process logic).
                    futures.append(
                        executor.submit(
                            process_function, pdf_path, model, streaming, include_bboxes
                        )
                    )

                # Wait for all futures to complete
                for future in concurrent.futures.as_completed(futures):
                    try:
                        result = future.result()
                        # Extract cost from result
                        cost = "N/A"
                        if result and "data" in result:
                            data = result["data"]
                            # Check for Direct usage (rare but possible)
                            if "usage" in data and "cost" in data["usage"]:
                                cost = str(data["usage"]["cost"])

                            # Check for Nested usage (Standard for GenAI and Requesty)
                            elif "data" in data and "usage" in data["data"]:
                                usage = data["data"]["usage"]
                                if "cost" in usage:
                                    cost = str(usage["cost"])
                                elif (
                                    "prompt_token_count" in usage
                                    and "candidates_token_count" in usage
                                ):
                                    input_tokens = usage.get("prompt_token_count", 0)
                                    output_tokens = usage.get(
                                        "candidates_token_count", 0
                                    )
                                    cost = calculate_genai_cost(
                                        model, input_tokens, output_tokens
                                    )

                        processing_time = result.get("data", {}).get("processing_time")
                        log_cost(
                            result.get("filename", "unknown"),
                            result.get("processor", choice),
                            result.get("model", model),
                            cost,
                            processing_time,
                        )
                    except Exception as exc:
                        error(f"Generated an exception: {exc}")
        else:
            # Process each PDF file sequentially
            for pdf_file in pdf_files:
                pdf_path = os.path.join(INPUT_DIRECTORY, pdf_file)
                info(f"Processing file: {pdf_file}")
                result = process_function(pdf_path, model, streaming, include_bboxes)

                # Extract cost from result
                cost = "N/A"
                if result and "data" in result:
                    data = result["data"]
                    # Check for Direct usage
                    if "usage" in data and "cost" in data["usage"]:
                        cost = str(data["usage"]["cost"])

                    # Check for Nested usage (Standard for GenAI and Requesty)
                    elif "data" in data and "usage" in data["data"]:
                        usage = data["data"]["usage"]
                        if "cost" in usage:
                            cost = str(usage["cost"])
                        elif (
                            "prompt_token_count" in usage
                            and "candidates_token_count" in usage
                        ):
                            input_tokens = usage.get("prompt_token_count", 0)
                            output_tokens = usage.get("candidates_token_count", 0)
                            cost = calculate_genai_cost(
                                model, input_tokens, output_tokens
                            )

                processing_time = result.get("data", {}).get("processing_time")
                log_cost(
                    result.get("filename", pdf_file),
                    result.get("processor", choice),
                    result.get("model", model),
                    cost,
                    processing_time,
                )

    except OSError as e:
        error(str(e))
        return


def validate_input_directory() -> None:
    """Validate that the input directory exists.

    Raises:
        SystemExit: If the input directory doesn't exist.
    """
    if not os.path.exists(INPUT_DIRECTORY):
        error(f"Input directory '{INPUT_DIRECTORY}' does not exist.")
        sys.exit(1)
    info(f"Input directory '{INPUT_DIRECTORY}' found.")


def start_process(choice: Optional[str] = None) -> None:
    """Main processing function that orchestrates the PDF processing workflow.

    Args:
        choice: Optional processing choice. If None, user will be prompted.
    """
    # Validate input directory
    validate_input_directory()

    # Get or validate the processing choice
    if choice is None:
        choice = get_user_choice()
    else:
        try:
            choice = validate_and_normalize_choice(choice)
        except ValueError as e:
            error(str(e))
            sys.exit(1)

    info(f"Selected option: {choice}")

    # Get model selection based on the processing choice
    if choice == GENAI_OPTION:
        selected_model = show_model_selection_menu(GENAI_MODELS, GENAI_OPTION)
    else:  # REQUESTY_OPTION
        selected_model = show_model_selection_menu(REQUESTY_MODELS, REQUESTY_OPTION)

    # Get concurrency preference
    is_concurrent = get_concurrency_choice()

    # Determine streaming preference based on concurrency
    if is_concurrent:
        # If concurrent is enabled, we force streaming to False to avoid mixed output
        streaming = False
        info("Concurrency enabled: Streaming disabled automatically.")
    else:
        # If not concurrent, we ask for streaming preference
        streaming = get_streaming_choice()
        info(f"Streaming enabled: {streaming}")

    # Get bounding box preference
    include_bboxes = get_bbox_choice()
    info(f"Include bounding boxes: {include_bboxes}")

    # Process all PDF files with the selected method, model, and preferences
    process_pdf_files(choice, selected_model, streaming, is_concurrent, include_bboxes)


def parse_arguments() -> argparse.Namespace:
    """Parse command line arguments.

    Returns:
        Parsed arguments namespace.
    """
    parser = argparse.ArgumentParser(
        description="Process PDF data with different options."
    )
    parser.add_argument(
        "--choice", "-c", help="Processing choice: 1, 2, genai, or requesty"
    )
    return parser.parse_args()


def main() -> None:
    """Main application entry point."""
    args = parse_arguments()

    info("Application starting...")
    start_process(args.choice)
    info("Application finished")


if __name__ == "__main__":
    main()
