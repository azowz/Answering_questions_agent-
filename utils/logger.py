import logging
import os
import yaml

def setup_logger(name=__name__, config_path="configs/config.yaml"):
    """
    Sets up a logger with the specified name and configuration.
    """
    # Load config to get logging level and file path
    log_level = logging.INFO
    log_file = "app.log"
    
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)
            log_config = config.get("logging", {})
            level_str = log_config.get("level", "INFO")
            log_level = getattr(logging, level_str.upper(), logging.INFO)
            log_file = log_config.get("file_path", "app.log")

    logger = logging.getLogger(name)
    logger.setLevel(log_level)

    # Create handlers
    c_handler = logging.StreamHandler()
    f_handler = logging.FileHandler(log_file)
    
    c_handler.setLevel(log_level)
    f_handler.setLevel(log_level)

    # Create formatters and add it to handlers
    format_str = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    formatter = logging.Formatter(format_str)
    c_handler.setFormatter(formatter)
    f_handler.setFormatter(formatter)

    # Add handlers to the logger
    if not logger.handlers:
        logger.addHandler(c_handler)
        logger.addHandler(f_handler)

    return logger
