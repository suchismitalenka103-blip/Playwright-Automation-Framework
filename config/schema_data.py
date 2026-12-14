"""Customer attributes used by the live Schema Design scenario."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SchemaAttribute:
    code: str
    name: str
    datatype: str


SCHEMA_ATTRIBUTES = (
    SchemaAttribute("CUST_ID", "Customer ID", "Integer"),
    SchemaAttribute("CUST_AGE", "Customer Age", "Integer"),
    SchemaAttribute("PIN_CODE", "PIN Code", "Integer"),
    SchemaAttribute("LOYALTY_POINTS", "Loyalty Points", "Integer"),
    SchemaAttribute("TOTAL_ORDERS", "Total Orders", "Integer"),
    SchemaAttribute("ANNUAL_INCOME", "Annual Income", "Double"),
    SchemaAttribute("ACCOUNT_BALANCE", "Account Balance", "Double"),
    SchemaAttribute("LAST_PURCHASE_AMOUNT", "Last Purchase Amount", "Double"),
    SchemaAttribute("DISCOUNT_PERCENT", "Discount Percentage", "Double"),
    SchemaAttribute("IS_ACTIVE", "Active Customer", "Boolean"),
    SchemaAttribute("IS_VERIFIED", "Email Verified", "Boolean"),
    SchemaAttribute("IS_PREMIUM", "Premium Customer", "Boolean"),
    SchemaAttribute("FIRST_NAME", "First Name", "String"),
    SchemaAttribute("LAST_NAME", "Last Name", "String"),
    SchemaAttribute("EMAIL", "Email Address", "String"),
    SchemaAttribute("MOBILE", "Mobile Number", "String"),
    SchemaAttribute("GENDER", "Gender", "String"),
    SchemaAttribute("ADDRESS", "Customer Address", "String"),
    SchemaAttribute("CITY", "City", "String"),
    SchemaAttribute("STATE", "State", "String"),
    SchemaAttribute("COUNTRY", "Country", "String"),
    SchemaAttribute("CUSTOMER_TYPE", "Customer Type", "String"),
    SchemaAttribute("DOB", "Date of Birth", "Date"),
    SchemaAttribute("REG_DATE", "Registration Date", "Date"),
    SchemaAttribute("LAST_PURCHASE_DATE", "Last Purchase Date", "Date"),
    SchemaAttribute("PREFERRED_CONTACT_TIME", "Preferred Contact Time", "Time"),
    SchemaAttribute("LAST_CALL_TIME", "Last Call Time", "Time"),
    SchemaAttribute("FOLLOWUP_TIME", "Follow-up Time", "Time"),
    SchemaAttribute("CREATED_AT", "Created Date Time", "DateTime"),
    SchemaAttribute("UPDATED_AT", "Updated Date Time", "DateTime"),
    SchemaAttribute("LAST_INTERACTION", "Last Interaction DateTime", "DateTime"),
    SchemaAttribute("NEXT_FOLLOWUP", "Next Follow-up DateTime", "DateTime"),
)
