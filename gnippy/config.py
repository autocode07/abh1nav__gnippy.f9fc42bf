# -*- coding: utf-8 -*-

try:
    import configparser as ConfigParser

except ImportError:
    import ConfigParser

import os

from gnippy.errors import ConfigFileNotFoundException, IncompleteConfigurationException


def get_default_config_file_path():
    """
        Returns the absolute path to the default placement of the
        config file (~/.gnippy)
    """
    # --- This section has been borrowed from boto ------------------------
    # Copyright (c) 2006,2007 Mitch Garnaat http://garnaat.org/
    # Copyright (c) 2011 Chris Moyer http://coredumped.org/
    # https://raw.github.com/boto/boto/develop/boto/pyami/config.py
    #
    # If running in Google App Engine there is no "user" and
    # os.path.expanduser() will fail. Attempt to detect this case and use a
    # no-op expanduser function in this case.
    try:
        os.path.expanduser('~')
        expanduser = os.path.expanduser
    except (AttributeError, ImportError):
        # This is probably running on App Engine.
        expanduser = (lambda x: x)
    # ---End borrowed section ---------------------------------------------
    return os.path.join(expanduser("~"), ".gnippy")


def get_config(config_file_path=None):
    """
        Parses the .gnippy file at the provided location.
        Returns a dictionary with all the possible configuration options,
        with None for the options that were not provided.
    """
    if not os.path.isfile(config_file_path):
        raise ConfigFileNotFoundException("Could not find %s" % config_file_path)

    # Attempt to parse the config file
    result = {}
    parser = ConfigParser.SafeConfigParser()
    parser.read(config_file_path)

    # These are all the configurable settings by setting
    options = {
        "Credentials": ('username', 'password'),
        "PowerTrack": ("url", )
    }

    for section in options:
        keys = options[section]
        values = {}
        for key in keys:
            try:
                values[key] = parser.get(section, key)
            except ConfigParser.NoOptionError:
                values[key] = None
            except ConfigParser.NoSectionError:
                values[key] = None

        result[section] = values

    return result


def resolve(kwarg_dict):
    """
        Look for auth and url info in the kwargs.
        If they don't exist check for the environment variables
        GNIPPY_URL
        GNIPPY_AUTH_USERNAME
        GNIPPY_AUTH_PASSWORD
        If they don't exist, look for a config file path and resolve auth & url info from it.
        If no config file path exists, try to load the config file from the default path.
        If this method returns without errors, the dictionary is guaranteed to contain:
        {
            "auth": ("username", "password"),
            "url": "PowerTrackUrl"
        }
    """
    # Check if auth and url are already in kwargs
    auth = kwarg_dict.get('auth')
    url = kwarg_dict.get('url')
    
    # If auth or url are missing, try environment variables
    if not auth or not url:
        env_username = os.environ.get('GNIPPY_AUTH_USERNAME')
        env_password = os.environ.get('GNIPPY_AUTH_PASSWORD')
        env_url = os.environ.get('GNIPPY_URL')
        
        if not auth and env_username and env_password:
            auth = (env_username, env_password)
        
        if not url and env_url:
            url = env_url
    
    # If still missing auth or url, try config file
    if not auth or not url:
        config_file_path = kwarg_dict.get('config_file_path')
        
        # If no config file path provided, use default
        if not config_file_path:
            config_file_path = get_default_config_file_path()
        
        # Try to load config file
        try:
            config = get_config(config_file_path)
            
            # Get auth from config if not already set
            if not auth:
                username = config['Credentials']['username']
                password = config['Credentials']['password']
                if username and password:
                    auth = (username, password)
            
            # Get url from config if not already set
            if not url:
                url = config['PowerTrack']['url']
                
        except ConfigFileNotFoundException:
            # Config file doesn't exist, continue with what we have
            pass
    
    # Validate that we have all required information
    if not auth or not auth[0] or not auth[1]:
        raise IncompleteConfigurationException("Missing authentication credentials")
    
    if not url:
        raise IncompleteConfigurationException("Missing PowerTrack URL")
    
    # Update the kwarg_dict with resolved values
    kwarg_dict['auth'] = auth
    kwarg_dict['url'] = url
