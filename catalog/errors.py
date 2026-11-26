class CatalogError(Exception):
    
    pass

class InvalidEntityError(CatalogError):
    
    pass

class DuplicateIdError(CatalogError):

    pass

class ItemNotFoundError(CatalogError):

    pass

class UnsupportedVersionError(CatalogError):

    pass

class CorruptedFileError(CatalogError):

    pass