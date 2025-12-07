"""
AWS AppConfig Helper

Retrieves configuration values from AWS AppConfig with caching.
"""

import boto3
import logging
import os
from typing import Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

appconfig_client = boto3.client('appconfigdata')

# In-memory cache for AppConfig values
# Format: {config_key: (value, expiration_timestamp)}
_config_cache = {}
_cache_ttl_seconds = 60  # Cache for 1 minute


def get_config_value(
    application: str,
    environment: str,
    configuration: str,
    default: Optional[str] = None
) -> str:
    """
    Retrieve a configuration value from AWS AppConfig with caching.

    Args:
        application: AppConfig application name
        environment: AppConfig environment name
        configuration: AppConfig configuration profile name
        default: Default value if retrieval fails

    Returns:
        Configuration value as string

    Raises:
        ValueError: If configuration not found and no default provided
    """
    cache_key = f"{application}/{environment}/{configuration}"

    # Check cache first
    if cache_key in _config_cache:
        value, expiration = _config_cache[cache_key]
        if datetime.now() < expiration:
            logger.debug(f"Using cached config value for {cache_key}")
            return value

    try:
        # Start configuration session
        session_response = appconfig_client.start_configuration_session(
            ApplicationIdentifier=application,
            EnvironmentIdentifier=environment,
            ConfigurationProfileIdentifier=configuration
        )

        session_token = session_response['InitialConfigurationToken']

        # Get latest configuration
        config_response = appconfig_client.get_latest_configuration(
            ConfigurationToken=session_token
        )

        config_value = config_response['Configuration'].read().decode('utf-8')

        # Cache the value
        expiration = datetime.now() + timedelta(seconds=_cache_ttl_seconds)
        _config_cache[cache_key] = (config_value, expiration)

        logger.info(f"Retrieved config from AppConfig: {cache_key} = {config_value}")
        return config_value

    except Exception as e:
        logger.error(f"Error retrieving config from AppConfig: {e}")

        if default is not None:
            logger.info(f"Using default value for {cache_key}: {default}")
            return default

        raise ValueError(f"Failed to retrieve config {cache_key} and no default provided")


def get_bedrock_model_id() -> str:
    """
    Get the Bedrock model ID from AppConfig.

    Retrieves from: personal-agent/prod/bedrock-model-id
    Falls back to environment variable BEDROCK_MODEL_ID if AppConfig fails.

    Returns:
        Bedrock model ID string
    """
    app_name = os.environ.get('APPCONFIG_APPLICATION', 'personal-agent')
    env_name = os.environ.get('APPCONFIG_ENVIRONMENT', 'prod')
    config_name = 'bedrock-model-id'

    # Fallback to environment variable
    default_model = os.environ.get('BEDROCK_MODEL_ID', 'us.amazon.nova-premier-v1:0')

    try:
        return get_config_value(
            application=app_name,
            environment=env_name,
            configuration=config_name,
            default=default_model
        )
    except Exception as e:
        logger.warning(f"Failed to get model ID from AppConfig, using default: {e}")
        return default_model
