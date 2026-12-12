import { useCallback, useState } from "react";

import {
  clearDirectionTodos,
  loadDirectionTodos,
  removeDirectionTodo,
  saveDirectionTodos,
  upsertDirectionTodo,
  type DirectionTodo,
} from "../lib/directionTodos";

export function useDirectionTodos() {
  const [todos, setTodos] = useState<DirectionTodo[]>(() =>
    loadDirectionTodos(),
  );

  const addTodo = useCallback((todo: DirectionTodo) => {
    setTodos((current) => {
      const next = upsertDirectionTodo(current, todo);
      saveDirectionTodos(next);
      return next;
    });
  }, []);

  const removeTodo = useCallback((id: string) => {
    setTodos((current) => {
      const next = removeDirectionTodo(current, id);
      saveDirectionTodos(next);
      return next;
    });
  }, []);

  const clearTodos = useCallback(() => {
    clearDirectionTodos();
    setTodos([]);
  }, []);

  return {
    todos,
    addTodo,
    removeTodo,
    clearTodos,
  };
}
