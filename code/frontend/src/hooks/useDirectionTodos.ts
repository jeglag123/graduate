import { useCallback, useState } from "react";

import {
  clearDirectionTodos,
  loadDirectionTodosState,
  removeDirectionTodo,
  restoreDirectionTodo,
  saveDirectionTodos,
  setDirectionTodoStatus,
  upsertDirectionTodo,
  type DirectionTodo,
  type DirectionTodoStatus,
} from "../lib/directionTodos";

export function useDirectionTodos() {
  const [initial] = useState(loadDirectionTodosState);
  const [todos, setTodos] = useState<DirectionTodo[]>(initial.todos);
  const [storageNotice, setStorageNotice] = useState(initial.notice);

  const addTodo = useCallback((todo: DirectionTodo) => {
    setTodos((current) => {
      const next = upsertDirectionTodo(current, todo);
      saveDirectionTodos(next);
      return next;
    });
    setStorageNotice(null);
  }, []);

  const removeTodo = useCallback((id: string) => {
    setTodos((current) => {
      const next = removeDirectionTodo(current, id);
      saveDirectionTodos(next);
      return next;
    });
  }, []);

  const restoreTodo = useCallback((todo: DirectionTodo) => {
    setTodos((current) => {
      const next = restoreDirectionTodo(current, todo);
      saveDirectionTodos(next);
      return next;
    });
  }, []);

  const changeStatus = useCallback(
    (id: string, status: DirectionTodoStatus) => {
      setTodos((current) => {
        const next = setDirectionTodoStatus(current, id, status);
        saveDirectionTodos(next);
        return next;
      });
    },
    [],
  );

  const clearTodos = useCallback(() => {
    clearDirectionTodos();
    setTodos([]);
    setStorageNotice(null);
  }, []);

  return {
    todos,
    storageNotice,
    addTodo,
    removeTodo,
    restoreTodo,
    changeStatus,
    clearTodos,
  };
}
