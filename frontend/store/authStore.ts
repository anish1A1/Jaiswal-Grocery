// This is an Zustand store for authentication state management in a frontend application.

import { create } from "domain";
import {persist} from "zustand/middleware";
import { AuthTokens, User } from "@/types/api";

