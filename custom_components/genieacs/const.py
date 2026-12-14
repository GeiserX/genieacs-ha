"""Constants for the GenieACS integration."""

from typing import Final

DOMAIN: Final = "genieacs"

CONF_NBI_URL: Final = "nbi_url"
CONF_VERIFY_SSL: Final = "verify_ssl"
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_ONLINE_THRESHOLD: Final = "online_threshold"

DEFAULT_NBI_URL: Final = "http://localhost:7557"
DEFAULT_VERIFY_SSL: Final = True
DEFAULT_SCAN_INTERVAL: Final = 60
DEFAULT_TIMEOUT: Final = 15
DEFAULT_TASK_TIMEOUT: Final = 130
ONLINE_THRESHOLD_SECONDS: Final = 300

MIN_SCAN_INTERVAL: Final = 10
MAX_SCAN_INTERVAL: Final = 3600
MIN_ONLINE_THRESHOLD: Final = 30
MAX_ONLINE_THRESHOLD: Final = 86400

# TR-069 parameter roots
TR181_ROOT: Final = "Device"
TR098_ROOT: Final = "InternetGatewayDevice"

# Common parameter suffixes (relative to root)
PARAM_MANUFACTURER: Final = "DeviceInfo.Manufacturer"
PARAM_MODEL: Final = "DeviceInfo.ModelName"
PARAM_SERIAL: Final = "DeviceInfo.SerialNumber"
PARAM_SOFTWARE_VERSION: Final = "DeviceInfo.SoftwareVersion"
PARAM_HARDWARE_VERSION: Final = "DeviceInfo.HardwareVersion"
PARAM_UPTIME: Final = "DeviceInfo.UpTime"
PARAM_WAN_IP: Final = (
    "WANDevice.1.WANConnectionDevice.1.WANIPConnection.1.ExternalIPAddress"
)
PARAM_WAN_PPP_IP: Final = (
    "WANDevice.1.WANConnectionDevice.1.WANPPPConnection.1.ExternalIPAddress"
)
PARAM_WIFI_SSID_TR181: Final = "WiFi.SSID.1.SSID"
PARAM_WIFI_SSID_TR098: Final = "LANDevice.1.WLANConfiguration.1.SSID"

# Optical power paths for fiber ONTs as (parameter_path, divisor_to_dBm).
# TR-181 Device:2.16 reports OpticalSignalLevel and TransmitOpticalLevel in
# thousandths of dBm (divisor 1000.0); common vendor extensions report dBm.
OPTICAL_RX_PATHS: Final[tuple[tuple[str, float], ...]] = (
    ("Device.Optical.Interface.1.OpticalSignalLevel", 1000.0),
    ("Device.Optical.Interface.1.RxPower", 1.0),
    ("InternetGatewayDevice.WANDevice.1.X_GponInterafceConfig.RXPower", 1.0),
    ("InternetGatewayDevice.WANDevice.1.X_HW_OpticalInfo.RxPower", 1.0),
    ("InternetGatewayDevice.WANDevice.1.X_ZTE-COM_OpticalInfo.RxPower", 1.0),
)
OPTICAL_TX_PATHS: Final[tuple[tuple[str, float], ...]] = (
    ("Device.Optical.Interface.1.TransmitOpticalLevel", 1000.0),
    ("Device.Optical.Interface.1.TxPower", 1.0),
    ("InternetGatewayDevice.WANDevice.1.X_GponInterafceConfig.TXPower", 1.0),
    ("InternetGatewayDevice.WANDevice.1.X_HW_OpticalInfo.TxPower", 1.0),
    ("InternetGatewayDevice.WANDevice.1.X_ZTE-COM_OpticalInfo.TxPower", 1.0),
)

# Service names and attributes
SERVICE_REFRESH_OBJECT: Final = "refresh_object"
SERVICE_SET_PARAMETER: Final = "set_parameter"
ATTR_DEVICE_ID: Final = "device_id"
ATTR_OBJECT_NAME: Final = "object_name"
ATTR_PARAMETER_NAME: Final = "parameter_name"
ATTR_PARAMETER_VALUE: Final = "parameter_value"
ATTR_PARAMETER_TYPE: Final = "parameter_type"
