import streamlit as st
import requests
import json
import pandas as pd

st.set_page_config(page_title="DZ4P Data Explorer", layout="wide")
st.title("🔍 DZ4P Campaign Data Explorer")

# --- API Keys from secrets ---
#SQ_API_KEY = st.secrets.get("SQUARESPACE_API_KEY", "")
#AN_API_KEY = st.secrets.get("ACTION_NETWORK_API_KEY", "")
SQ_API_KEY = "d486804a-023d-4485-b42b-bbefa2733c94"
AN_API_KEY = "f8059765fd58edbde4cf3990a04c6999"

if not SQ_API_KEY or not AN_API_KEY:
    st.error("Missing API keys. Add SQUARESPACE_API_KEY and ACTION_NETWORK_API_KEY to your Streamlit secrets.")
    st.stop()

# ============================================================
# SQUARESPACE: Pull Profiles
# ============================================================
def get_squarespace_profiles(api_key, max_pages=10):
    """Pull all profiles from Squarespace Profiles API."""
    url = "https://api.squarespace.com/1.0/profiles"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "User-Agent": "DZ4P-Campaign/1.0",
    }
    all_profiles = []
    page = 0
    while url and page < max_pages:
        resp = requests.get(url, headers=headers)
        if resp.status_code != 200:
            st.error(f"Squarespace API error {resp.status_code}: {resp.text}")
            break
        data = resp.json()
        profiles = data.get("profiles", [])
        all_profiles.extend(profiles)
        # pagination
        next_url = data.get("pagination", {}).get("nextPageUrl")
        url = next_url
        page += 1
    return all_profiles


# ============================================================
# ACTION NETWORK: Pull People
# ============================================================
def get_action_network_people(api_key, max_pages=10):
    """Pull people from Action Network API v2."""
    url = "https://actionnetwork.org/api/v2/people"
    headers = {
        "Content-Type": "application/json",
        "OSDI-API-Token": api_key,
    }
    all_people = []
    page = 0
    while url and page < max_pages:
        resp = requests.get(url, headers=headers)
        if resp.status_code != 200:
            st.error(f"Action Network API error {resp.status_code}: {resp.text}")
            break
        data = resp.json()
        people = data.get("_embedded", {}).get("osdi:people", [])
        all_people.extend(people)
        # pagination
        next_link = data.get("_links", {}).get("next", {}).get("href")
        url = next_link
        page += 1
    return all_people


def get_action_network_tags(api_key, max_pages=5):
    """Pull tags from Action Network API v2."""
    url = "https://actionnetwork.org/api/v2/tags"
    headers = {
        "Content-Type": "application/json",
        "OSDI-API-Token": api_key,
    }
    all_tags = []
    page = 0
    while url and page < max_pages:
        resp = requests.get(url, headers=headers)
        if resp.status_code != 200:
            st.error(f"Action Network Tags API error {resp.status_code}: {resp.text}")
            break
        data = resp.json()
        tags = data.get("_embedded", {}).get("osdi:tags", [])
        all_tags.extend(tags)
        next_link = data.get("_links", {}).get("next", {}).get("href")
        url = next_link
        page += 1
    return all_tags


# ============================================================
# UI
# ============================================================
tab1, tab2, tab3 = st.tabs(["📋 Squarespace Profiles", "✊ Action Network People", "🏷️ Action Network Tags"])

with tab1:
    st.subheader("Squarespace Profiles")
    if st.button("Pull Squarespace Profiles", key="sq_pull"):
        with st.spinner("Calling Squarespace API..."):
            profiles = get_squarespace_profiles(SQ_API_KEY)
        
        if not profiles:
            st.warning("No profiles returned. Either the site has no form submissions yet, or the API key doesn't have Profiles permission.")
            st.subheader("Raw API Response (for debugging)")
            # Do a single raw call so you can see what's happening
            raw_resp = requests.get(
                "https://api.squarespace.com/1.0/profiles",
                headers={
                    "Authorization": f"Bearer {SQ_API_KEY}",
                    "User-Agent": "DZ4P-Campaign/1.0",
                },
            )
            st.code(f"Status: {raw_resp.status_code}")
            try:
                st.json(raw_resp.json())
            except:
                st.code(raw_resp.text)
        else:
            st.success(f"Found {len(profiles)} profiles")
            
            # Flatten to dataframe
            rows = []
            for p in profiles:
                row = {
                    "id": p.get("id", ""),
                    "firstName": p.get("firstName", ""),
                    "lastName": p.get("lastName", ""),
                    "email": p.get("email", ""),
                    "hasAccount": p.get("hasAccount", ""),
                    "isCustomer": p.get("isCustomer", ""),
                    "acceptsMarketing": p.get("acceptsMarketing", ""),
                    "createdOn": p.get("createdOn", ""),
                }
                # Include address if present
                addr = p.get("address")
                if addr and isinstance(addr, dict):
                    row["address_line1"] = addr.get("address1", "")
                    row["address_city"] = addr.get("city", "")
                    row["address_state"] = addr.get("state", "")
                    row["address_zip"] = addr.get("postalCode", "")
                rows.append(row)
            
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True)
            
            # Raw JSON expander
            with st.expander("Raw JSON (first 5)"):
                st.json(profiles[:5])

with tab2:
    st.subheader("Action Network People")
    if st.button("Pull Action Network People", key="an_pull"):
        with st.spinner("Calling Action Network API..."):
            people = get_action_network_people(AN_API_KEY)
        
        if not people:
            st.warning("No people found in Action Network, or API key issue.")
            raw_resp = requests.get(
                "https://actionnetwork.org/api/v2/people",
                headers={
                    "Content-Type": "application/json",
                    "OSDI-API-Token": AN_API_KEY,
                },
            )
            st.code(f"Status: {raw_resp.status_code}")
            try:
                st.json(raw_resp.json())
            except:
                st.code(raw_resp.text)
        else:
            st.success(f"Found {len(people)} people")
            
            rows = []
            for p in people:
                emails = p.get("email_addresses", [])
                email = emails[0].get("address", "") if emails else ""
                phones = p.get("phone_numbers", [])
                phone = phones[0].get("number", "") if phones else ""
                addr = {}
                addrs = p.get("postal_addresses", [])
                if addrs:
                    addr = addrs[0]
                
                row = {
                    "given_name": p.get("given_name", ""),
                    "family_name": p.get("family_name", ""),
                    "email": email,
                    "phone": phone,
                    "city": addr.get("locality", ""),
                    "state": addr.get("region", ""),
                    "zip": addr.get("postal_code", ""),
                    "created": p.get("created_date", ""),
                    "modified": p.get("modified_date", ""),
                    "languages": ", ".join(p.get("languages_spoken", [])),
                    "source": p.get("action_network:source", ""),
                }
                # grab custom fields if any
                custom = p.get("custom_fields", {})
                for k, v in custom.items():
                    row[f"custom:{k}"] = v
                
                rows.append(row)
            
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True)
            
            with st.expander("Raw JSON (first 3)"):
                st.json(people[:3])

with tab3:
    st.subheader("Action Network Tags")
    if st.button("Pull Action Network Tags", key="an_tags"):
        with st.spinner("Calling Action Network API..."):
            tags = get_action_network_tags(AN_API_KEY)
        
        if not tags:
            st.info("No tags found yet. This is expected if the group is new.")
            raw_resp = requests.get(
                "https://actionnetwork.org/api/v2/tags",
                headers={
                    "Content-Type": "application/json",
                    "OSDI-API-Token": AN_API_KEY,
                },
            )
            st.code(f"Status: {raw_resp.status_code}")
            try:
                st.json(raw_resp.json())
            except:
                st.code(raw_resp.text)
        else:
            st.success(f"Found {len(tags)} tags")
            rows = []
            for t in tags:
                rows.append({
                    "name": t.get("name", ""),
                    "created": t.get("created_date", ""),
                    "modified": t.get("modified_date", ""),
                })
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True)
