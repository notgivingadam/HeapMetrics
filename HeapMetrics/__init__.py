def classFactory(iface):
    from .plugin import HeapMetricsPlugin

    return HeapMetricsPlugin(iface)
