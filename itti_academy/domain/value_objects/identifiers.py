"""Value objects for identifiers used throughout the domain."""

# from dataclasses import dataclass
# from typing import NewType
# import uuid
# from datetime import datetime
#
# @dataclass(frozen=True)
# class UserId:
#     """Value object for user identification."""
#     value: str
#
#     def __post_init__(self):
#         if not self.value:
#             raise ValueError("User ID cannot be empty")
#         if len(self.value.strip()) == 0:
#             raise ValueError("User ID cannot be blank")
#
#     def __str__(self) -> str:
#         return self.value
#
#
# @dataclass(frozen=True)
# class ConversationId:
#     """Value object for conversation identification."""
#     value: str
#
#     def __post_init__(self):
#         if not self.value:
#             raise ValueError("Conversation ID cannot be empty")
#         # Validate UUID format
#         try:
#             uuid.UUID(self.value)
#         except ValueError:
#             raise ValueError("Conversation ID must be a valid UUID")
#
#     def __str__(self) -> str:
#         return self.value
#
#     @classmethod
#     def generate(cls) -> 'ConversationId':
#         """Generate a new conversation ID."""
#         return cls(str(uuid.uuid4()))
#
#
# @dataclass(frozen=True)
# class SessionId:
#     """Value object for session identification."""
#     value: str
#
#     def __post_init__(self):
#         if not self.value:
#             raise ValueError("Session ID cannot be empty")
#
#     def __str__(self) -> str:
#         return self.value
#
#     @classmethod
#     def generate(cls) -> 'SessionId':
#         """Generate a new session ID."""
#         return cls(str(uuid.uuid4()))
#
#
# @dataclass(frozen=True)
# class ProductId:
#     """Value object for financial product identification."""
#     value: str
#
#     def __post_init__(self):
#         if not self.value:
#             raise ValueError("Product ID cannot be empty")
#         if len(self.value.strip()) == 0:
#             raise ValueError("Product ID cannot be blank")
#
#     def __str__(self) -> str:
#         return self.value
#
#
# @dataclass(frozen=True)
# class AccountId:
#     """Value object for account identification."""
#     value: str
#
#     def __post_init__(self):
#         if not self.value:
#             raise ValueError("Account ID cannot be empty")
#         if len(self.value.strip()) == 0:
#             raise ValueError("Account ID cannot be blank")
#
#     def __str__(self) -> str:
#         return self.value
