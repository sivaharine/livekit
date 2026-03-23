import sys
try:
    from df.enhance import init_df
    df_model, df_state, _ = init_df()
    print("Type of df_state:", type(df_state))
    print("If it's a list/tuple, first element type:", type(df_state[0]) if isinstance(df_state, (list, tuple)) else "N/A")
except Exception as e:
    print("Error:", e)
